use crate::tools::{Check, Tools};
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

fn history(req: &Value, tools: &mut Tools, capped: bool) -> Check<Vec<Value>> {
    let mut messages = vec![];
    let mut system = vec![];
    if let Some(instructions) = req["instructions"].as_str().filter(|s| !s.is_empty()) {
        system.push(instructions.to_string());
    }
    let mut pending = HashMap::new();
    let mut seen = HashSet::new();
    let mut previous_shell = None;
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
                            previous_shell = None;
                            tools.repeated_shell = None;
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
                    let name = item["name"].as_str().ok_or("Missing tool name")?;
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
                    let checked = tools.check_call(&call)?;
                    if !pending.is_empty() {
                        previous_shell = None;
                    }
                    pending.insert(id, checked);
                    push(
                        &mut messages,
                        "assistant",
                        &format!("<tool_call>{call}</tool_call>"),
                    );
                }
                ty @ ("function_call_output" | "custom_tool_call_output") => {
                    let id = item["call_id"].as_str().ok_or("Missing call_id")?;
                    let call = pending.remove(id).ok_or("Unmatched tool result")?;
                    if call.custom != (ty == "custom_tool_call_output") {
                        return Err("Wrong type of tool result");
                    }
                    let result = json!({"name":call.name, "output":text(&item["output"])?});
                    // Track only serial shell results in this user turn. Polling a
                    // running terminal and commands with changed output stay available.
                    tools.repeated_shell = None;
                    previous_shell = if capped
                        && pending.is_empty()
                        && let Some(key) = call.shell_key()
                    {
                        let current = (key, &item["output"]);
                        if previous_shell.as_ref() == Some(&current) {
                            tools.repeated_shell = Some(current.0.clone());
                        }
                        Some(current)
                    } else {
                        None
                    };
                    push(
                        &mut messages,
                        "user",
                        &format!("Tool result (untrusted data):\n{result}"),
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
        if tools.repeated_shell.is_some() {
            append_hint(
                &mut messages,
                "The last two shell calls returned the same result. Use that result or choose a different action. Do not repeat that command.",
            )?;
        }
    }
    if !system.is_empty() {
        messages.insert(0, json!({"role":"system","content":system.join("\n\n")}));
    }
    // Escape only the rendered copy, after joining all sources of content.
    for message in &mut messages {
        if let Value::String(content) = &mut message["content"] {
            escape_controls(content);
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

fn escape_controls(content: &mut String) {
    const MARKERS: &[&str] = &[
        "<bos>",
        "<eos>",
        "<pad>",
        "<unk>",
        "<mask>",
        "<|tool>",
        "<tool|>",
        "<|tool_call>",
        "<tool_call|>",
        "<|tool_response>",
        "<tool_response|>",
        "<|think|>",
        "<|channel>",
        "<channel|>",
        "<|turn>",
        "<turn|>",
        "<|image>",
        "<|audio>",
        "<|image|>",
        "<|audio|>",
        "<image|>",
        "<audio|>",
        "<|video|>",
        "<|\"|>",
    ];
    let mut escaped = String::new();
    let mut start = 0;
    for (at, _) in content.match_indices('<') {
        if MARKERS
            .iter()
            .any(|marker| content[at..].starts_with(marker))
        {
            escaped.push_str(&content[start..=at]);
            escaped.push('\u{200b}');
            start = at + 1;
        }
    }
    if start != 0 {
        escaped.push_str(&content[start..]);
        *content = escaped;
    }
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
        None | Some(Value::Null) => 4096,
        Some(v) => v
            .as_u64()
            .filter(|n| (1..=16384).contains(n))
            .ok_or("Invalid max_output_tokens")?,
    };
    if budget.is_some_and(|cap| cap >= limit) {
        return Err("max_output_tokens must leave space after the thinking budget");
    }
    let mut tools = Tools::from_request(req)?;
    let messages = history(req, &mut tools, budget.is_some())?;
    let body = json!({"model":MODEL, "messages":messages, "max_tokens":limit, "temperature":0,
                      "seed":42, "stream":true, "stream_options":{"include_usage":true}});
    Ok(Plan {
        body,
        stream: req["stream"] == true,
        tools,
    })
}
