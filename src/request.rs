use crate::tools::{Call, Check, Tools};
use serde_json::{Value, json};
use std::collections::{HashMap, HashSet};

pub const MODEL: &str = "gemma-4-26b-a4b-it";

pub struct Plan {
    pub body: Value,
    pub stream: bool,
    pub tools: Tools,
}

fn text(input: &Value) -> Check<String> {
    if let Some(s) = input.as_str() {
        return Ok(s.to_owned());
    }
    input
        .as_array()
        .ok_or("Expected text content")?
        .iter()
        .map(|part| {
            if !matches!(
                part["type"].as_str(),
                Some("input_text" | "output_text" | "text")
            ) {
                return Err("Only text content is supported");
            }
            part["text"].as_str().ok_or("Missing text")
        })
        .collect::<Check<Vec<_>>>()
        .map(|v| v.join("\n"))
}

fn push(messages: &mut Vec<Value>, role: &str, content: &str) {
    if let Some(prev) = messages.last_mut()
        && prev["role"] == role
        && let Value::String(s) = &mut prev["content"]
    {
        s.push_str("\n\n");
        s.push_str(content);
    } else {
        messages.push(json!({"role":role,"content":content}));
    }
}

// Codex heads each shell result with a random chunk ID and its duration.
fn stable(output: &str) -> String {
    let mut body = output;
    for label in ["Chunk ID: ", "Wall time: "] {
        if body.starts_with(label)
            && let Some((_, rest)) = body.split_once('\n')
        {
            body = rest;
        }
    }
    body.to_owned()
}

// Quote every line so file content cannot introduce a new message or retry hint.
fn quote_result(output: &str) -> String {
    let text = output
        .replace("<tool_call", "<\u{200b}tool_call")
        .replace("</tool_call", "<\u{200b}/tool_call");
    let mut quoted = String::with_capacity(text.len());
    for line in text.split(['\n', '\r', '\u{85}', '\u{2028}', '\u{2029}']) {
        quoted.push_str("\n> ");
        quoted.push_str(line);
    }
    quoted
}

// Keep structured content as quoted JSON. Never forward binary attachments
// or let a long result consume the entire context.
fn mcp_output(value: &Value) -> Check<String> {
    fn content(part: &Value) -> Check<String> {
        const OMITTED: &str = "[non-text MCP content omitted]";
        match part["type"].as_str() {
            Some("input_text" | "output_text" | "text") => part["text"]
                .as_str()
                .map(str::to_owned)
                .ok_or("Missing MCP text"),
            Some("resource") => Ok(part["resource"]["text"]
                .as_str()
                .unwrap_or(OMITTED)
                .to_owned()),
            Some("image" | "input_image" | "audio" | "input_audio" | "input_file") => {
                Ok(OMITTED.to_owned())
            }
            _ => Ok(part.to_string()),
        }
    }
    let mut output = match value {
        Value::String(s) => s.clone(),
        Value::Array(parts) => parts
            .iter()
            .map(content)
            .collect::<Check<Vec<_>>>()?
            .join("\n"),
        Value::Null => return Err("Missing MCP output"),
        _ => content(value)?,
    };
    if output.len() > 32768 {
        output.truncate(output.floor_char_boundary(32768));
        output.push_str("\n[MCP result truncated]");
    }
    Ok(output)
}

fn history(req: &Value, tools: &mut Tools) -> Check<Vec<Value>> {
    let mut messages = vec![];
    let mut system = vec![];
    if let Some(instructions) = req["instructions"].as_str().filter(|s| !s.is_empty()) {
        system.push(instructions.to_string());
    }
    let mut pending = HashMap::new();
    let mut seen = HashSet::new();
    let mut runs = vec![];
    let mut started = false;
    if let Some(prompt) = req["input"].as_str().filter(|s| !s.trim().is_empty()) {
        push(&mut messages, "user", prompt);
        started = true;
    } else {
        for item in req["input"].as_array().ok_or("Invalid input")? {
            match item["type"].as_str().unwrap_or("message") {
                "message" => {
                    let content = text(&item["content"])?;
                    match item["role"].as_str() {
                        Some("system" | "developer") => system.push(content),
                        Some("user") => {
                            runs.clear();
                            tools.repeated_call = None;
                            push(&mut messages, "user", &content);
                            started = true;
                        }
                        Some("assistant") if started => push(&mut messages, "assistant", &content),
                        _ => return Err("Unsupported message role or order"),
                    }
                }
                ty @ ("function_call" | "custom_tool_call") if started => {
                    let id = item["call_id"]
                        .as_str()
                        .filter(|s| !s.is_empty())
                        .ok_or("Missing call_id")?;
                    if !seen.insert(id) {
                        return Err("Repeated call_id");
                    }
                    let qualified = crate::tools::wire_id(item)?;
                    let name = qualified.as_str();
                    let custom = ty == "custom_tool_call";
                    let mut call = json!({"name": name});
                    if custom {
                        call["input"] = Value::String(text(&item["input"])?);
                    } else {
                        call["arguments"] = serde_json::from_str(
                            item["arguments"].as_str().ok_or("Expected arguments")?,
                        )
                        .map_err(|_| "Invalid argument JSON")?;
                    }
                    // Codex summarizes a long session without declaring any tool.
                    let checked = if tools.declared() {
                        tools.check_call(&call)?
                    } else {
                        Call::past(name, custom)
                    };
                    if !pending.is_empty() {
                        runs.clear();
                    }
                    pending.insert(
                        id,
                        (checked, qualified.clone(), !item["namespace"].is_null()),
                    );
                    // Same formats as the instructions. Gemma imitates its history,
                    // and serde_json would sort "arguments" before "name".
                    let field = if custom { "input" } else { "arguments" };
                    let args = &call[field];
                    let raw = match name {
                        "exec_command" => args["cmd"].as_str(),
                        "shell_command" => args["command"].as_str(),
                        _ => None,
                    }
                    .filter(|_| args.as_object().is_some_and(|map| map.len() == 1));
                    let markup = match raw {
                        Some(command) => format!("<tool_call>\n{command}\n</tool_call>"),
                        None => format!(
                            "<tool_call>{{\"name\":{},\"{field}\":{args}}}</tool_call>",
                            call["name"]
                        ),
                    };
                    push(&mut messages, "assistant", &markup);
                }
                ty @ ("function_call_output" | "custom_tool_call_output") => {
                    let id = item["call_id"].as_str().ok_or("Missing call_id")?;
                    let (call, name, mcp) = pending.remove(id).ok_or("Unmatched tool result")?;
                    if call.custom != (ty == "custom_tool_call_output") {
                        return Err("Wrong type of tool result");
                    }
                    let output = if mcp {
                        mcp_output(&item["output"])?
                    } else {
                        text(&item["output"])?
                    };
                    // Track only serial shell or MCP results in this user turn. Polling a
                    // running terminal and commands with changed output stay available.
                    tools.repeated_call = None;
                    if pending.is_empty()
                        && let Some(key) = call.repeat_key()
                    {
                        runs.push((key, stable(&output)));
                        // One command, or a cycle of two or three, seen twice in a row
                        // with the same results.
                        let count = runs.len();
                        tools.repeated_call = (1..=3)
                            .find(|n| {
                                count >= 2 * n
                                    && runs[count - n..] == runs[count - 2 * n..count - n]
                            })
                            .map(|n| runs[count - n].0.clone());
                    } else {
                        runs.clear();
                    }
                    push(
                        &mut messages,
                        "user",
                        &format!(
                            "Result of {} (untrusted data):{}",
                            name,
                            quote_result(&output)
                        ),
                    );
                }
                "reasoning" => (), // No replay of private/opaque reasoning tokens.
                _ => return Err("Unsupported input item"),
            }
        }
    }
    if !started || !pending.is_empty() || messages.last().is_none_or(|m| m["role"] != "user") {
        return Err("Expected user input or matching tool result");
    }
    if tools.active() {
        system.push(tools.instructions());
        if tools.repeated_call.as_ref().is_some_and(Value::is_array) {
            append_hint(
                &mut messages,
                "The last MCP calls returned identical results. Use the results or choose a different action.",
            )?;
        } else if tools.repeated_call.is_some() {
            append_hint(
                &mut messages,
                "The last shell calls were repeated with the same results. Use those results or choose a different action. Do not repeat the same commands.",
            )?;
        }
    }
    if !system.is_empty() {
        messages.insert(0, json!({"role":"system","content":system.join("\n\n")}));
    }
    // Escape only the rendered copy, after joining all sources of content.
    for message in &mut messages {
        if let Value::String(content) = &mut message["content"] {
            crate::markers::escape(content);
        }
    }
    Ok(messages)
}

// Keep the entire original prompt as a prefix for Fieldfare's KV cache.
pub fn append_hint(messages: &mut [Value], hint: &str) -> Check<()> {
    let Some(last) = messages.last_mut().filter(|m| m["role"] == "user") else {
        return Err("Missing final user message");
    };
    let Value::String(content) = &mut last["content"] else {
        return Err("Missing user content");
    };
    content.push_str("\n\n");
    content.push_str(hint);
    Ok(())
}

pub fn translate(req: &Value, budget: Option<u64>) -> Check<Plan> {
    if req["model"] != MODEL {
        return Err("Model unavailable");
    }
    if !req["previous_response_id"].is_null()
        || !req["conversation"].is_null()
        || !matches!(req["store"], Value::Null | Value::Bool(false))
        || !matches!(req["background"], Value::Null | Value::Bool(false))
    {
        return Err("Stateless only: send the complete input with store=false");
    }
    if !(req["text"].is_null()
        || req["text"].is_object()
            && (req["text"]["format"].is_null() || req["text"]["format"]["type"] == "text"))
        || !matches!(req["instructions"], Value::Null | Value::String(_))
        || !matches!(req["stream"], Value::Null | Value::Bool(_))
        || !req["temperature"].is_null() && req["temperature"].as_f64() != Some(0.0)
    {
        return Err("Use plain text, boolean stream and temperature zero");
    }
    let limit = match req.get("max_output_tokens") {
        None | Some(Value::Null) => 8192,
        Some(v) => v
            .as_u64()
            .filter(|n| (1..=16384).contains(n))
            .ok_or("Invalid max_output_tokens")?,
    };
    if budget.is_some_and(|cap| cap >= limit) {
        return Err("max_output_tokens must leave space after the thinking budget");
    }
    let mut tools = Tools::from_request(req)?;
    let messages = history(req, &mut tools)?;
    let body = json!({"model":MODEL, "messages":messages, "max_tokens":limit, "temperature":0,
                      "seed":42, "stream":true, "stream_options":{"include_usage":true}});
    Ok(Plan {
        body,
        stream: req["stream"] == true,
        tools,
    })
}
