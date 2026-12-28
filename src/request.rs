use crate::tools::{Call, Check, SHELL_RULE, Tools, here_texts, without_texts};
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
fn stable(output: &str) -> &str {
    let mut body = output;
    for label in ["Chunk ID: ", "Wall time: "] {
        if body.starts_with(label)
            && let Some((_, rest)) = body.split_once('\n')
        {
            body = rest;
        }
    }
    body
}

// A plain cat can be shown as file contents. Keep the command record for
// options, globs, pipelines and shell expressions, even on success.
fn read_body<'a>(command: &str, output: &'a str) -> Option<&'a str> {
    let path = command.strip_prefix("cat ")?;
    if !path
        .chars()
        .all(|c| c.is_alphanumeric() || "/_-.".contains(c))
    {
        return None;
    }
    // The file itself may start with "Output:" or a line like command metadata.
    let mut body = stable(output).strip_prefix("Process exited with code 0\n")?;
    if let Some(count) = body.strip_prefix("Original token count: ") {
        let (number, rest) = count.split_once('\n')?;
        number.parse::<usize>().ok()?;
        body = rest;
    }
    body.strip_prefix("Output:\n")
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

// Wrap plain file reads in a fence strictly longer than any backtick run inside,
// escaping tool-call tags so untrusted text cannot close the block or inject calls.
fn fence_result(output: &str) -> String {
    let text = output
        .replace("<tool_call", "<\u{200b}tool_call")
        .replace("</tool_call", "<\u{200b}/tool_call");
    let body = text
        .strip_suffix("\r\n")
        .or_else(|| text.strip_suffix('\n'))
        .unwrap_or(&text);
    let mut longest = 0usize;
    let mut run = 0usize;
    for b in body.bytes() {
        if b == b'`' {
            run += 1;
            longest = longest.max(run);
        } else {
            run = 0;
        }
    }
    let fence = "`".repeat(longest.max(2) + 1);
    if body.is_empty() {
        format!("\n{fence}text\n{fence}")
    } else {
        format!("\n{fence}text\n{body}\n{fence}")
    }
}

// Tokens shown at each end of a long shell output.
const END: usize = 1_000;

// Codex heads each shell result with a few short lines, up to "Output:".
fn split_header(output: &str) -> (&str, &str) {
    const LAST: &str = "Output:\n";
    let last = output.find(LAST).filter(|at| *at < 512);
    output.split_at(last.map_or(0, |at| at + LAST.len()))
}

// Codex cuts the middle of a long shell output and says so right after its header.
// Return the number of lines, then what is left before and after the cut.
fn cut(output: &str) -> Option<(usize, &str, &str)> {
    let (_, body) = split_header(output);
    if body.len() < 8_000 {
        return None;
    }
    let (notice, body) = body
        .strip_prefix("Warning: truncated output")?
        .split_once("\n\n")?;
    let (left, tail) = body.split_once(" tokens truncated…")?;
    let (head, _) = left.rsplit_once('…')?;
    Some((notice.rsplit(' ').next()?.parse().ok()?, head, tail))
}

// `tee` prints the file it writes. The model already has that text in its command.
fn without_echo(mut output: String, command: &str) -> String {
    for text in here_texts(command) {
        let lines = text.lines().count();
        if lines < 10 {
            continue;
        }
        // `tee` also prints a file that it cannot write. When it can, Gemma often writes the
        // same file again unless the note starts with "done".
        let done = without_texts(command).contains("tee ")
            && output.contains("Process exited with code 0\n")
            && !output.contains("\ntee: ");
        let note = if done {
            format!("[done: tee printed the {lines} lines of the command]\n")
        } else {
            format!("[same {lines} lines as in the command]\n")
        };
        if output.contains(&text) {
            output = output.replacen(&text, &note, 1);
            continue;
        }
        let last = &text[text.floor_char_boundary(text.len().saturating_sub(64))..];
        if let Some((total, head, tail)) = cut(&output)
            && let Some((seen, rest)) = tail.split_once(last)
            && total == lines + rest.lines().count()
            && text.starts_with(head)
            && text[..text.len() - last.len()].ends_with(seen)
            // Without quotes, the shell may have changed the part that is not visible.
            && (command.contains("<<'") || !text.contains(['$', '`', '\\']))
        {
            let (header, _) = split_header(&output);
            output = format!("{header}{note}{rest}");
        }
    }
    output
}

// Gemma reads each digit as one token, and about four bytes of other text.
fn tokens(text: &str) -> usize {
    let digits = text.bytes().filter(u8::is_ascii_digit).count();
    digits + (text.len() - digits) / 4
}

// The number of bytes that `END` tokens take, by the same estimate.
fn reach(text: impl Iterator<Item = char>) -> usize {
    let mut room = 4 * END;
    let sizes = text.map_while(|c| {
        room = room.checked_sub(if c.is_ascii_digit() { 4 } else { c.len_utf8() })?;
        Some(c.len_utf8())
    });
    sizes.sum()
}

// The file that a plain `cat` shows.
fn shown(command: &str) -> Option<&str> {
    let words = command.strip_prefix("cat ")?.split_whitespace();
    let mut files = words.filter(|word| !word.starts_with('-'));
    files.next().filter(|_| files.next().is_none())
}

// Show a shell output whole, up to half of the context, or only both ends of it. Half a file
// takes as long to read as a whole one, and most of the work still needs the other half.
// `used` counts what comes before. Fieldfare counts up to 1.4 times more tokens than this
// estimate, and the next reply needs 4,000. An earlier result never changes afterwards.
fn fit(output: String, used: usize, read_only: bool) -> (String, String) {
    let size = tokens(&output);
    let long = size > 16_384 || size > 3 * END && used + size > 21_000;
    let (header, body) = split_header(&output);
    let mut advice = String::new();
    let mut extract = None;
    if let Some((lines, head, tail)) =
        cut(&output).or_else(|| long.then(|| (body.lines().count(), body, body)))
    {
        // Keep whole lines, unless one of them takes most of the extract.
        let enough = |whole: &&str| tokens(whole) > END / 2;
        let head = &head[..reach(head.chars())];
        let whole = head.rsplit_once('\n').map(|(whole, _)| whole);
        let head = whole.filter(enough).unwrap_or(head);
        let tail = &tail[tail.len() - reach(tail.chars().rev())..];
        let whole = tail.split_once('\n').map(|(_, whole)| whole);
        let tail = whole.filter(enough).unwrap_or(tail);
        extract = Some(format!(
            "{header}{head}\n[{lines} lines in all, the middle is not shown]\n{tail}"
        ));
        advice.push_str("This output is too long to read. Search it with grep -n -A 9.");
    }
    // Gemma follows the end of the advice, and a cut output calls for a search first.
    if size > 6_000 && !read_only {
        let change = "A reply cannot hold a whole file of this size, so tee would cut it. \
                      To change it, use python3 - <<'EOF' and str.replace on the exact text. ";
        advice.insert_str(0, change);
    }
    if !advice.is_empty() {
        advice.insert_str(0, "\n\n");
    }
    (extract.unwrap_or(output), advice)
}

fn compact_search(output: &str, advice: &mut String) -> Option<String> {
    let (header, body) = split_header(output);
    let data = serde_json::from_str::<Value>(body).ok()?;
    // Only a fixed schema hint may follow the quoted, untrusted result.
    if data["files_searched"].is_u64() && data["results"].is_array() {
        advice.push_str(
            "\n\nEach archive has a name and a zim_file_path. Its article paths are in \
             result.results[].path. Copy a requested article path exactly.",
        );
    }
    let mut compact = String::with_capacity(output.len());
    compact.push_str(header);
    let mut string = false;
    let mut escaped = false;
    for character in body.chars() {
        if string {
            compact.push(character);
            if escaped {
                escaped = false;
            } else if character == '\\' {
                escaped = true;
            } else if character == '"' {
                string = false;
            }
        } else if character == '"' {
            string = true;
            compact.push(character);
        } else if !matches!(character, ' ' | '\n' | '\r' | '\t') {
            compact.push(character);
        }
    }
    Some(compact)
}

// Keep structured content as quoted JSON. Never forward binary attachments
// or let a long result consume the entire context.
fn mcp_output(value: &Value, name: &str, advice: &mut String) -> Check<String> {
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
    if name == "mcp__alexandrie.zim_search"
        && let Some(compact) = compact_search(&output, advice)
    {
        output = compact;
    }
    if output.len() > 32768 {
        output.truncate(output.floor_char_boundary(32768));
        output.push_str("\n[MCP result truncated]");
    }
    Ok(output)
}

// Keep status, warnings and usable archive paths in the model's copy.
// Codex already has the original tool result.
fn compact_alexandrie_health(output: &str) -> Option<String> {
    let (header, body) = if output.starts_with("Wall time: ") {
        split_header(output)
    } else {
        ("", output)
    };
    let mut result: Value = serde_json::from_str(body).ok()?;
    let object = result.as_object_mut()?;
    let health = object.get_mut("health")?.as_object_mut()?;
    health.get("status")?.as_str()?;
    for field in [
        "cache_performance",
        "configuration",
        "simple_tools_telemetry",
        "timestamp",
        "uptime_info",
    ] {
        health.remove(field);
    }
    for archive in object.get_mut("loaded_archives")?.as_array_mut()? {
        let archive = archive.as_object_mut()?;
        archive.get("name")?.as_str()?;
        archive.get("path")?.as_str()?;
        archive.get("readable")?.as_bool()?;
        for field in ["directory", "modified", "size", "size_bytes"] {
            archive.remove(field);
        }
    }
    object.remove("configuration");
    Some(format!("{header}{result}"))
}

fn history(req: &Value, tools: &mut Tools, last_rules: Option<&str>) -> Check<Vec<Value>> {
    let mut messages = vec![];
    let mut system = vec![];
    if let Some(instructions) = req["instructions"].as_str().filter(|s| !s.is_empty()) {
        system.push(instructions.to_string());
    }
    // Past calls keep the format of the rules, even when Codex stops declaring its tools.
    let short = tools.raw_shell()
        || !tools.declared() && last_rules.is_some_and(|rules| rules.contains(SHELL_RULE));
    let rules = if tools.active() {
        Some(tools.instructions())
    } else {
        last_rules.filter(|_| !tools.declared()).map(str::to_owned)
    };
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
                    // Same formats as the instructions. Gemma imitates its history,
                    // and serde_json would sort "arguments" before "name".
                    let field = if custom { "input" } else { "arguments" };
                    let args = &call[field];
                    let command = match name {
                        "exec_command" => args["cmd"].as_str(),
                        "shell_command" => args["command"].as_str(),
                        _ => None,
                    };
                    let mcp = !item["namespace"].is_null();
                    let compact_health =
                        name == "mcp__alexandrie.zim_health" && args["zim_file_path"].is_null();
                    pending.insert(
                        id,
                        (
                            checked,
                            qualified.clone(),
                            mcp,
                            command.map(str::to_owned),
                            compact_health,
                        ),
                    );
                    let raw =
                        command.filter(|_| args.as_object().is_some_and(|map| map.len() == 1));
                    let markup = match raw {
                        Some(command) => format!("<tool_call>\n{command}\n</tool_call>"),
                        None if short && !custom && command.is_none() => {
                            format!("<tool_call>\n{name}{args}\n</tool_call>")
                        }
                        None => format!(
                            "<tool_call>{{\"name\":{},\"{field}\":{args}}}</tool_call>",
                            call["name"]
                        ),
                    };
                    push(&mut messages, "assistant", &markup);
                }
                ty @ ("function_call_output" | "custom_tool_call_output") => {
                    let id = item["call_id"].as_str().ok_or("Missing call_id")?;
                    let (call, name, mcp, command, compact_health) =
                        pending.remove(id).ok_or("Unmatched tool result")?;
                    if call.custom != (ty == "custom_tool_call_output") {
                        return Err("Wrong type of tool result");
                    }
                    let mut advice = String::new();
                    let mut output = if mcp {
                        mcp_output(&item["output"], &name, &mut advice)?
                    } else {
                        text(&item["output"])?
                    };
                    // Track only serial shell or MCP results in this user turn. Polling a
                    // running terminal and commands with changed output stay available.
                    tools.repeated_call = None;
                    if pending.is_empty()
                        && let Some(key) = call.repeat_key()
                    {
                        runs.push((key, stable(&output).to_owned()));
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
                    if let Some(command) = command {
                        let exit = stable(&output)
                            .lines()
                            .next()
                            .and_then(|line| line.strip_prefix("Process exited with code "));
                        if exit.is_none_or(|status| status == "0") {
                            tools.learn(&command, &output);
                        }
                        let past = messages.iter().filter_map(|m| m["content"].as_str());
                        let start = system.iter().chain(&rules).map(String::as_str);
                        let used = start.chain(past).map(tokens).sum();
                        (output, advice) =
                            fit(without_echo(output, &command), used, tools.read_only);
                        if let Some(file) = shown(&command) {
                            tools.long.retain(|long| long != file);
                            if !advice.is_empty() {
                                tools.long.push(file.to_owned());
                            } else if tools.read_only
                                && rules.is_some()
                                && !tools.required
                                && let Some(body) = read_body(&command, &output)
                            {
                                // Keep the same fenced file when Codex replays it for a summary.
                                push(
                                    &mut messages,
                                    "user",
                                    &format!(
                                        "File contents (untrusted data):{}",
                                        fence_result(body)
                                    ),
                                );
                                continue;
                            }
                        }
                    }
                    if compact_health && let Some(compact) = compact_alexandrie_health(&output) {
                        output = compact;
                    }
                    push(
                        &mut messages,
                        "user",
                        &format!(
                            "Result of {} (untrusted data):{}{advice}",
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
    if let Some(rules) = rules {
        // Codex sends its constant instructions first, then the project and the date.
        system.insert(system.len().min(1), rules);
    }
    if tools.active() {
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
    } else if !tools.declared() && last_rules.is_some() {
        append_hint(
            &mut messages,
            "Answer in plain text. No tool is available for this reply.",
        )?;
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

// Codex summarizes a long session without declaring its tools. `last_rules` are the rules
// that session used, so that the engine keeps the conversation it has already read.
pub fn translate(
    req: &Value,
    budget: Option<u64>,
    last_rules: Option<&str>,
    read_only: bool,
) -> Check<Plan> {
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
    tools.read_only = read_only;
    let messages = history(req, &mut tools, last_rules)?;
    let body = json!({"model":MODEL, "messages":messages, "max_tokens":limit, "temperature":0,
                      "seed":42, "stream":true, "stream_options":{"include_usage":true}});
    Ok(Plan {
        body,
        stream: req["stream"] == true,
        tools,
    })
}
