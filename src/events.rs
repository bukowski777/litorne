use crate::request::MODEL;
use crate::tools::{CLOSE, Call, CallError, Check, OPEN, Tools};
use serde_json::{Value, json};
use std::io::Write;
use std::time::{Instant, SystemTime, UNIX_EPOCH};
use tokio::sync::mpsc::Sender;

const CALL_LINE: &str = "\n<tool_call";
const MISSING_DELIMITER: &str = "<tool_call{";
// Gemma can repeat one passage until the output limit. A file may hold a
// hundred equal lines, so a shorter repetition is left alone.
const REPEAT: usize = 2400;
pub const REPEATED: &str = "repeated";
const REPEAT_ERROR: &str = "Gemma kept repeating itself. Ask again in other words.";
const UNCONFIRMED: &str = "Unconfirmed tool request. This call was not sent to the client.";

const COUNTERS: [&str; 6] = [
    "prompt_n",
    "cache_n",
    "prompt_ms",
    "predicted_n",
    "predicted_ms",
    "reasoning_n",
];

pub enum Retry {
    Confirm(Call),
    Repair(String),
    Answer(&'static str),
}

#[derive(Clone, Copy)]
struct Counts {
    prompt: u64,
    output: u64,
    reasoning: u64,
    forced: Option<bool>,
    cached: u64,
    processed: u64,
}

pub fn id(prefix: &str) -> String {
    let mut bytes = [0; 16];
    getrandom::fill(&mut bytes).expect("system entropy unavailable");
    format!("{prefix}_{:032x}", u128::from_le_bytes(bytes))
}

fn part(text: &str) -> Value {
    json!({"type":"output_text", "text":text, "annotations":[], "logprobs":[]})
}

pub struct Events {
    pub tx: Option<Sender<String>>,
    response: Value,
    sequence: u64,
    message_id: String,
    text: String,
    sent: usize,
    call: Option<Call>,
    retry_counts: Option<Counts>,
    started: bool,
    pub tools: Tools,
    passes: Vec<Value>,
    retry: Option<(&'static str, Option<&'static str>)>,
}

impl Events {
    pub fn new(tools: Tools, tx: Option<Sender<String>>) -> Self {
        Self {
            tx,
            tools,
            sequence: 0,
            message_id: id("msg"),
            text: String::new(),
            sent: 0,
            call: None,
            retry_counts: None,
            started: false,
            passes: vec![],
            retry: None,
            response: json!({"id":id("resp"), "object":"response",
                "created_at":SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs(),
                "model":MODEL, "status":"in_progress", "store":false, "parallel_tool_calls":false,
                "output":[], "error":null, "incomplete_details":null, "usage":null}),
        }
    }

    pub fn record(&mut self, begin: Instant, reason: &str, timings: &Value) {
        let mut pass = json!({"ms":begin.elapsed().as_millis() as u64, "length":reason == "length", "repeated":reason == REPEATED});
        for key in COUNTERS {
            if timings[key].is_number() {
                pass[key] = timings[key].clone();
            }
        }
        self.passes.push(pass);
    }

    // Counters and fixed diagnostics only. Never add prompts, output or arguments.
    pub fn log(&self, begin: Instant, mode: &str, error: Option<&'static str>) {
        let line = json!({"ts":SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs(),
            "ms":begin.elapsed().as_millis() as u64, "mode":mode, "passes":self.passes,
            "retry":self.retry.map(|r| r.0), "problem":self.retry.and_then(|r| r.1), "error":error});
        let _ = writeln!(std::io::stderr(), "{line}");
    }

    async fn emit(&mut self, kind: &str, mut event: Value) -> Check<()> {
        if let Some(tx) = &self.tx {
            event["type"] = Value::String(kind.to_owned());
            event["sequence_number"] = self.sequence.into();
            self.sequence += 1;
            tx.send(format!("event: {kind}\ndata: {event}\n\n"))
                .await
                .map_err(|_| "Client disconnected")?;
        }
        Ok(())
    }

    async fn lifecycle(&mut self, kind: &str) -> Check<()> {
        self.emit(kind, json!({"response":self.response})).await
    }

    pub async fn start(&mut self) -> Check<()> {
        self.lifecycle("response.created").await?;
        self.lifecycle("response.in_progress").await
    }

    pub async fn failed(&mut self, message: &'static str) {
        // Close only the visible text. A rejected or partial tool candidate stays private.
        if self.started
            && let Ok(item) = self.end_text("incomplete").await
        {
            let _ = self
                .emit(
                    "response.output_item.done",
                    json!({"output_index":0,"item":item}),
                )
                .await;
            self.response["output"] = json!([item]);
        }
        self.response["status"] = "failed".into();
        self.response["error"] = json!({"code":"server_error", "message":message});
        let _ = self.lifecycle("response.failed").await;
    }

    pub async fn delta(&mut self, piece: &str) -> Check<()> {
        if piece.is_empty() {
            return Ok(());
        }
        self.text.push_str(piece);
        if self.text.len() > 2_097_152 {
            return Err("Model output too large");
        }
        if !self.started {
            let beginning = self.text.trim_start();
            if self.tools.active()
                && (OPEN.starts_with(beginning)
                    || beginning.starts_with(OPEN)
                    || beginning.starts_with(MISSING_DELIMITER))
            {
                if self.text.len() > 131_072 {
                    return Err("Tool call too large");
                }
                return Ok(());
            }
            if self.tools.required {
                return Err("Model did not supply the required call");
            }
            self.started = true;
            self.emit("response.output_item.added", json!({"output_index":0, "item":{
                "type":"message","id":self.message_id,"status":"in_progress","role":"assistant","content":[]}})).await?;
            self.emit(
                "response.content_part.added",
                json!({"output_index":0, "item_id":self.message_id,
                "content_index":0, "part":part("")}),
            )
            .await?;
        }
        let mut end = self.text.len();
        if self.tools.active() {
            // A tag may arrive one character at a time. Stream ordinary prose immediately,
            // retaining only a possible line marker and the payload that follows it.
            let pending = &self.text[self.sent..];
            if let Some(at) = pending.find(CALL_LINE) {
                end = self.sent + at;
            } else if let Some(at) = pending.rfind('\n')
                && CALL_LINE.starts_with(&pending[at..])
            {
                end = self.sent + at;
            }
        }
        self.flush_to(end).await
    }

    // Four copies or more of one passage fill the end of the reply: stop reading it.
    // shortcut: the engine sends its counts last, so these are estimates. No recorded loop
    // had more than one token per two bytes. Exact counts need an engine that stops by itself.
    pub fn repeated(&self) -> Option<(String, Value, Value)> {
        let text = self.text.as_bytes();
        let last = text.len().saturating_sub(REPEAT);
        let copied = |by: usize| text[last..] == text[last - by..text.len() - by];
        if !(1..=last.min(REPEAT / 3)).any(copied) {
            return None;
        }
        let n = text.len() / 2;
        Some((
            REPEATED.to_owned(),
            json!({"prompt_tokens":0, "completion_tokens":n}),
            json!({"predicted_n":n, "predicted_per_second":0.0}),
        ))
    }

    async fn flush_to(&mut self, end: usize) -> Check<()> {
        if end == self.sent {
            return Ok(());
        }
        let chunk = self.text[self.sent..end].to_owned();
        self.text_delta(chunk).await?;
        self.sent = end;
        Ok(())
    }

    async fn end_text(&mut self, status: &str) -> Check<Value> {
        self.text.truncate(self.sent);
        self.emit(
            "response.output_text.done",
            json!({"output_index":0, "item_id":self.message_id,
            "content_index":0,"text":self.text,"logprobs":[]}),
        )
        .await?;
        let content = part(&self.text);
        self.emit(
            "response.content_part.done",
            json!({"output_index":0, "item_id":self.message_id,
            "content_index":0, "part":content}),
        )
        .await?;
        self.started = false;
        Ok(
            json!({"type":"message","id":self.message_id,"status":status,"role":"assistant","content":[content]}),
        )
    }

    pub fn tools_active(&self) -> bool {
        self.tools.active()
    }

    fn quoted_call(&self) -> bool {
        let prose = self.text[..self.sent].trim_end();
        let example = prose
            .strip_suffix(':')
            .and_then(|s| s.split_whitespace().next_back())
            .is_some_and(|word| {
                ["example", "examples", "exemple", "exemples"]
                    .iter()
                    .any(|label| word.eq_ignore_ascii_case(label))
            });
        example || prose.contains("```") || prose.contains("~~~") || prose.contains(OPEN)
    }

    // Gemma can put an illustrative command between two paragraphs. Asking
    // for a standalone repair would turn the example into a real tool call.
    fn embedded_command(&self, pending: &str) -> bool {
        if !self.started || self.tools.required || !self.tools.read_only_shell() {
            return false;
        }
        let Some((body, tail)) = pending.split_once(CLOSE) else {
            return false;
        };
        !tail.trim().is_empty()
            && !tail.contains("<tool_call")
            && !tail.contains(CLOSE)
            && self
                .tools
                .parse(&pending[..body.len() + CLOSE.len()])
                .is_ok_and(|call| call.is_shell())
    }

    pub fn pending_call(&mut self) -> Check<Option<Retry>> {
        let pending = &self.text[self.sent..];
        if !self.tools.active() || pending.trim().is_empty() {
            return Ok(None);
        }
        if self.started
            && (!pending
                .strip_prefix(CALL_LINE)
                .is_some_and(|tail| tail.is_empty() || tail.starts_with(['>', '{']))
                || self.quoted_call())
        {
            return Ok(None);
        }
        if pending.len() > 131_072 {
            return Err("Tool call too large");
        }
        // A missing '>' and a call after prose both require exact confirmation
        // if the candidate is valid. Invalid candidates never reach the client.
        let repaired = pending
            .trim_start()
            .strip_prefix(MISSING_DELIMITER)
            .map(|rest| format!("{OPEN}{{{rest}"));
        match self.tools.parse(repaired.as_deref().unwrap_or(pending)) {
            Ok(call) if self.started || repaired.is_some() => {
                self.retry = Some(("confirm", None));
                Ok(Some(Retry::Confirm(call)))
            }
            Ok(call) => {
                self.call = Some(call);
                Ok(None)
            }
            Err(CallError::Malformed(_)) if self.embedded_command(pending) => {
                self.text
                    .push_str("\n\nLitorne did not send the embedded command for execution.");
                Ok(None)
            }
            Err(CallError::Malformed(problem)) => {
                self.retry = Some(("repair", Some(problem)));
                Ok(Some(Retry::Repair(problem.into())))
            }
            Err(CallError::Unknown) => {
                self.retry = Some(("repair", Some("Unknown tool")));
                Ok(Some(Retry::Repair(format!(
                    "Unknown tool. Choose from these available tools: {}.",
                    self.tools.enabled_names()
                ))))
            }
            // The work is often done by then. Ask for the answer instead of losing the turn.
            Err(CallError::Repeated(problem)) if !self.tools.required => {
                self.retry = Some(("answer", Some(problem)));
                Ok(Some(Retry::Answer(problem)))
            }
            Err(CallError::Blocked(problem) | CallError::Repeated(problem)) => Err(problem),
        }
    }

    // Gemma sometimes writes over a file that it has not read, and invents its content.
    pub fn unread(&mut self) -> Option<Retry> {
        let file = self.tools.unread(self.call.as_ref()?)?;
        self.call = None;
        self.retry = Some(("repair", Some("Unread file")));
        Some(Retry::Repair(format!(
            "{file} already exists and you have not read it. Read it first with cat {file}, so that nothing is lost."
        )))
    }

    // A cut tool call may end at its opening tag. In visible prose, whitespace
    // alone does not distinguish an interrupted code example from a normal answer.
    pub fn stopped(&self) -> bool {
        self.call.is_none()
            && (if self.started {
                self.text.matches('`').count() % 2 == 1
            } else {
                self.text.ends_with(char::is_whitespace)
            })
    }

    pub fn retry_format(&self) -> &'static str {
        self.tools.retry_format()
    }

    pub fn verifier(&self) -> Self {
        Self::new(self.tools.clone(), None)
    }

    pub async fn verify(
        &mut self,
        request: Retry,
        retry: Self,
        reason: &str,
        usage: &Value,
        timings: &Value,
    ) -> Check<()> {
        if reason == "length" {
            return Err("Tool retry reached the output limit. Try smaller chunks.");
        }
        if reason != "stop" && reason != REPEATED {
            return Err(UNCONFIRMED);
        }
        if let Retry::Answer(problem) = request {
            if !retry.started || reason == REPEATED || retry.text.contains("tool_call>") {
                return Err(problem);
            }
            self.retry_counts = Some(Self::read_counts(usage, timings)?);
            self.text.truncate(self.sent);
            let gap = if self.started { "\n\n" } else { "" };
            // Gemma may overstate what it did. Say why the turn ends here.
            let answer = retry.text.trim();
            return self
                .delta(&format!("{gap}{answer}\n\nLitorne stopped this turn: Gemma was repeating the same command. Check the result."))
                .await;
        }
        let call = if retry.started {
            // A normal answer declines an optional call after visible prose.
            // Keep only what the client saw before the candidate.
            if !matches!(request, Retry::Confirm(_))
                || !self.started
                || self.text[..self.sent].trim().is_empty()
                || retry.text.trim().is_empty()
                || retry.text.contains("<tool_call")
                || retry.text.contains("</tool_call")
            {
                return Err(UNCONFIRMED);
            }
            None
        } else {
            let call = self.tools.parse(&retry.text).map_err(|problem| {
                if reason == REPEATED {
                    REPEAT_ERROR
                } else {
                    problem.into()
                }
            })?;
            if let Retry::Confirm(expected) = request
                && call != expected
            {
                return Err(UNCONFIRMED);
            }
            Some(call)
        };
        self.retry_counts = Some(Self::read_counts(usage, timings)?);
        self.call = call;
        self.text.truncate(self.sent);
        Ok(())
    }

    async fn text_delta(&mut self, delta: String) -> Check<()> {
        self.emit(
            "response.output_text.delta",
            json!({"output_index":0, "item_id":self.message_id,
            "content_index":0, "delta":delta, "logprobs":[]}),
        )
        .await
    }

    async fn tool(&mut self, call: Call, index: usize) -> Check<Value> {
        let (ty, key, prefix, delta, done) = if call.custom {
            (
                "custom_tool_call",
                "input",
                "ctc",
                "response.custom_tool_call_input.delta",
                "response.custom_tool_call_input.done",
            )
        } else {
            (
                "function_call",
                "arguments",
                "fc",
                "response.function_call_arguments.delta",
                "response.function_call_arguments.done",
            )
        };
        let iid = id(prefix);
        let mut item = json!({"type":ty, "id":iid, "name":call.name, "call_id":id("call"),
            "status":"in_progress", (key):""});
        if let Some(ns) = &call.namespace {
            item["namespace"] = ns.clone().into();
        }
        self.emit(
            "response.output_item.added",
            json!({"output_index":index,"item":item}),
        )
        .await?;
        self.emit(
            delta,
            json!({"output_index":index,"item_id":iid,"delta":call.data}),
        )
        .await?;
        let mut args = json!({"output_index":index,"item_id":iid,"name":call.name,(key):call.data});
        if let Some(ns) = call.namespace {
            args["namespace"] = ns.into();
        }
        self.emit(done, args).await?;
        item["status"] = "completed".into();
        item[key] = call.data.into();
        Ok(item)
    }

    pub fn counts(usage: &Value, timings: &Value) -> Check<(u64, u64)> {
        let counts = Self::read_counts(usage, timings)?;
        Ok((counts.prompt, counts.output))
    }

    fn read_counts(usage: &Value, timings: &Value) -> Check<Counts> {
        let prompt = usage["prompt_tokens"]
            .as_u64()
            .ok_or("Missing input usage")?;
        let output = usage["completion_tokens"]
            .as_u64()
            .ok_or("Missing output usage")?;
        let total = prompt.checked_add(output).ok_or("Invalid usage")?;
        let reasoning = match timings.get("reasoning_n") {
            None | Some(Value::Null) => 0,
            Some(value) => value
                .as_u64()
                .filter(|count| *count <= output)
                .ok_or("Missing or inconsistent Fieldfare thinking timings")?,
        };
        let reported_processed = match timings.get("prompt_n") {
            None | Some(Value::Null) => None,
            Some(value) => Some(value.as_u64().ok_or("Invalid cached input timings")?),
        };
        let (cached, processed) = match timings.get("cache_n") {
            None | Some(Value::Null) => {
                let processed = reported_processed.unwrap_or(prompt);
                let cached = prompt
                    .checked_sub(processed)
                    .ok_or("Invalid cached input timings")?;
                (cached, processed)
            }
            Some(value) => {
                let cached = value.as_u64().ok_or("Invalid cached input timings")?;
                let processed = prompt
                    .checked_sub(cached)
                    .ok_or("Invalid cached input timings")?;
                if reported_processed != Some(processed) {
                    return Err("Invalid cached input timings");
                }
                (cached, processed)
            }
        };
        if usage["total_tokens"].as_u64().is_some_and(|n| n != total)
            || timings["predicted_n"].as_u64() != Some(output)
            || timings["predicted_per_second"]
                .as_f64()
                .is_none_or(|rate| !rate.is_finite() || rate < 0.0)
        {
            return Err("Missing or inconsistent Fieldfare timings");
        }
        Ok(Counts {
            prompt,
            output,
            reasoning,
            forced: timings["reasoning_forced"].as_bool(),
            cached,
            processed,
        })
    }

    pub async fn finish(&mut self, reason: &str, usage: &Value, timings: &Value) -> Check<Value> {
        let incomplete = match reason {
            // Refuse a cut call. A complete one followed by another cut call is safe.
            "length" => self.call.is_none() || self.text.trim_end().ends_with(CLOSE),
            "stop" => false,
            REPEATED if self.call.is_none() && self.tools.read_only_shell() => {
                return Err(REPEAT_ERROR);
            }
            REPEATED => {
                if self.call.is_none() {
                    self.delta("\n\nLitorne stopped this reply: Gemma was repeating itself.")
                        .await?;
                }
                false
            }
            _ => return Err("Unexpected termination"),
        };
        let status = if incomplete {
            "incomplete"
        } else {
            "completed"
        };
        let first = Self::read_counts(usage, timings)?;
        let (mut prompt, mut tokens, mut reasoning, mut cached, mut processed) = (
            first.prompt,
            first.output,
            first.reasoning,
            first.cached,
            first.processed,
        );
        if let Some(second) = self.retry_counts {
            prompt = prompt.checked_add(second.prompt).ok_or("Invalid usage")?;
            tokens = tokens.checked_add(second.output).ok_or("Invalid usage")?;
            reasoning = reasoning
                .checked_add(second.reasoning)
                .ok_or("Invalid usage")?;
            cached = cached.checked_add(second.cached).ok_or("Invalid usage")?;
            processed = processed
                .checked_add(second.processed)
                .ok_or("Invalid usage")?;
        }
        let total = prompt.checked_add(tokens).ok_or("Invalid usage")?;
        self.response["usage"] = json!({"input_tokens":prompt, "output_tokens":tokens, "total_tokens":total,
            "input_tokens_details":{"cached_tokens":cached}, "output_tokens_details":{"reasoning_tokens":reasoning}});
        let mut stats = json!({});
        for key in [
            "predicted_n",
            "predicted_per_second",
            "predicted_ms",
            "prompt_n",
            "prompt_ms",
            "prompt_per_second",
            "cache_n",
            "reasoning_n",
        ] {
            if timings[key].is_number() {
                stats[key] = timings[key].clone();
            }
        }
        self.response["timings"] = if self.retry_counts.is_some() {
            json!({"cache_n":cached,"prompt_n":processed,"predicted_n":tokens,
                "reasoning_n":reasoning,"model_requests":2})
        } else {
            stats
        };
        if let Some(forced) = first.forced {
            let retry_forced = self.retry_counts.and_then(|c| c.forced).unwrap_or(false);
            self.response["timings"]["reasoning_forced"] = (forced || retry_forced).into();
        }
        if incomplete && reasoning > 0 && self.text.trim().is_empty() {
            return Err("Thinking used the output budget before producing a visible answer");
        }
        let item = if self.started {
            self.flush_to(self.text.len()).await?;
            self.end_text(status).await?
        } else if !incomplete && let Some(call) = self.call.take() {
            self.tool(call, 0).await?
        } else {
            return Err("Empty response or unfinished tool call");
        };
        self.emit(
            "response.output_item.done",
            json!({"output_index":0,"item":item}),
        )
        .await?;
        let mut output = vec![item];
        if let Some(call) = self.call.take() {
            let tool = self.tool(call, 1).await?;
            self.emit(
                "response.output_item.done",
                json!({"output_index":1,"item":tool}),
            )
            .await?;
            output.push(tool);
        }
        self.response["output"] = Value::Array(output);
        self.response["status"] = status.into();
        if incomplete {
            self.response["incomplete_details"] = json!({"reason":"max_output_tokens"});
        }
        self.lifecycle(if incomplete {
            "response.incomplete"
        } else {
            "response.completed"
        })
        .await?;
        Ok(self.response.take())
    }
}
