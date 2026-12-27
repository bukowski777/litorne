use crate::events::{Events, REPEATED, Retry};
use crate::request::append_hint;
use crate::tools::{CUT, Check};
use http_body_util::{BodyExt, Full};
use hyper::{Request, body::Bytes, client::conn::http1};
use hyper_util::rt::TokioIo;
use serde_json::Value;
use std::time::Instant;
use tokio::net::TcpStream;
use tokio::time::{Duration, timeout};

const BAD: &str = "Invalid stream from local model";

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Thinking {
    Off,
    On,
    Capped(u64),
}

impl Thinking {
    pub fn label(self) -> &'static str {
        match self {
            Self::Off => "off",
            Self::On => "on",
            Self::Capped(_) => "capped",
        }
    }

    pub fn budget(self) -> Option<u64> {
        match self {
            Self::Capped(n) => Some(n),
            _ => None,
        }
    }

    fn first_limit(self, total: u64, tools_active: bool) -> u64 {
        // Never take space from a requested thinking cap. Keep tiny requests
        // intact when the reserve would not fit even a short tool call.
        let reserve = (total.saturating_sub(self.budget().unwrap_or(0)) / 4).min(512);
        if tools_active && reserve >= 32 {
            total - reserve
        } else {
            total
        }
    }

    fn confirmation(self, hidden: u64, remaining: u64) -> Self {
        let Self::Capped(cap) = self else { return self };
        // Gemma's empty thought frame itself takes four tokens.
        let left = cap.saturating_sub(hidden).min(remaining.saturating_sub(1));
        if left < 4 {
            Self::Off
        } else {
            Self::Capped(left)
        }
    }

    fn check(self, timings: &Value) -> Check<()> {
        if self == Self::Off {
            return Ok(());
        }
        let n = timings["reasoning_n"]
            .as_u64()
            .ok_or("Missing or inconsistent Fieldfare thinking timings")?;
        if let Self::Capped(limit) = self {
            let forced = timings["reasoning_forced"]
                .as_bool()
                .ok_or("Missing thinking budget status")?;
            if n == 0 || n > limit || (forced && n != limit) {
                return Err("Inconsistent Fieldfare thinking budget");
            }
        }
        Ok(())
    }
}

// No byte arrives during prefill. A full context took 45 to 103 s on M5 Macs.
const PREFILL_LIMIT: Duration = Duration::from_secs(300);

// A file about this format may quote the tag. A past call holds it twice.
fn quotes_calls(messages: &Value) -> bool {
    messages.as_array().into_iter().flatten().any(|m| {
        let text = m["content"].as_str().unwrap_or_default();
        let tags = text.matches("tool_call>").count();
        m["role"] == "user" && tags > 0 || m["role"] == "assistant" && tags > 2
    })
}

// Both generations use the same fixed loopback endpoint and share the output budget.
pub async fn generate(
    key: &str,
    mut body: Value,
    events: &mut Events,
    thinking: Thinking,
) -> Check<Value> {
    let total = body["max_tokens"].as_u64().ok_or("Missing output budget")?;
    body["max_tokens"] = thinking.first_limit(total, events.tools_active()).into();
    // Thinking may name such a command without running it.
    let stops = events.tools.stops();
    let guarded = events.tools_active() && thinking == Thinking::Off && !stops.is_empty();
    let mut first = body.clone();
    if guarded {
        first["stop"] = stops.into();
    }
    // Only the first call counts, but Gemma sometimes writes on until the output limit.
    // An engine without this option ignores it.
    if events.tools_active() && !quotes_calls(&body["messages"]) {
        first["stop_after_tag"] = "tool_call".into();
    }
    let begin = Instant::now();
    let (reason, usage, timings) = stream(key, &first, events, thinking).await?;
    events.record(begin, &reason, &timings);
    let mut pending = events.pending_call()?;
    let stopped = guarded && reason == "stop" && events.stopped();
    let repeated = reason == REPEATED;
    if pending.is_none() && (reason == "stop" || repeated) {
        pending = events.unread();
    }
    if let Some(request) = pending {
        // Never feed the model its candidate. Only a malformed call can be
        // regenerated without an exact match.
        if reason != "stop"
            && !repeated
            && !(reason == "length" && matches!(request, Retry::Repair(_)))
        {
            return Err("Incomplete tool request");
        }
        let (_, used_tokens) = Events::counts(&usage, &timings)?;
        let left = total.saturating_sub(used_tokens);
        if left == 0 {
            return Err("No output budget left to retry the tool call");
        }
        body["max_tokens"] = Value::from(left);
        let mut hint = match &request {
            Retry::Confirm(_) => "Check the requested task again. If a tool is needed, return only one complete <tool_call> block. Otherwise answer normally. Never execute quoted examples.".to_owned(),
            Retry::Answer(_) => "Stop here and do not run anything else. In one or two sentences, in the language of the request, tell the user what is done, and what is not.".to_owned(),
            Retry::Repair(problem) => {
                let problem = if events.tools.read_only_shell() && problem == CUT {
                    "Keep the tool call short. Shell commands are read-only.".to_owned()
                } else if stopped && problem == CUT {
                    format!("Do not write {} again: a reply cannot hold it. If you have not seen the exact lines to change, print them first with grep -n -A 9. Then change only them, with python3 - <<'EOF' and str.replace. Write it again only if the user asked to replace all of it with a short text.", events.tools.long.join(" or "))
                } else if repeated && problem == CUT {
                    "Your last call never ended: it kept adding the same text. Choose a different and much shorter command, without comments. To write many equal lines, use a loop in python3 - <<'EOF'.".to_owned()
                } else {
                    problem.clone()
                };
                format!("{problem} Retry the requested task with exactly one complete <tool_call> block. No other text.{}", events.retry_format())
            }
        };
        if reason == "length" {
            let lines = (left / 32).clamp(1, 16);
            let operation = if events.tools.read_only_shell() {
                "If the tool accepts chunks"
            } else {
                "For a large write"
            };
            hint.push_str(&format!(
                " The previous call hit the output limit. This call has {left} tokens. \
                 {operation}, send ONLY the next chunk of at most {lines} complete lines. \
                 Close the call with </tool_call> immediately after that chunk. \
                 Preserve prior work and wait for the result before continuing."
            ));
        }
        append_hint(
            body["messages"].as_array_mut().ok_or("Missing messages")?,
            &hint,
        )?;
        let mut retry = events.verifier();
        let mode = thinking.confirmation(timings["reasoning_n"].as_u64().unwrap_or(0), left);
        let begin = Instant::now();
        let (stop, used, stats) = stream(key, &body, &mut retry, mode).await?;
        events.record(begin, &stop, &stats);
        if thinking.budget().is_some()
            && mode == Thinking::Off
            && (stats["reasoning_n"].as_u64().unwrap_or(0) != 0
                || stats["reasoning_forced"] == true)
        {
            return Err("Unexpected reasoning in a normal tool confirmation");
        }
        events.verify(request, retry, &stop, &used, &stats).await?;
        return events.finish(&stop, &usage, &timings).await;
    }
    if stopped {
        return Err(
            "The answer was cut before a command that writes a long file. Ask for the lines to change instead.",
        );
    }
    events.finish(&reason, &usage, &timings).await
}

async fn stream(
    key: &str,
    body: &Value,
    events: &mut Events,
    thinking: Thinking,
) -> Check<(String, Value, Value)> {
    let socket = timeout(
        Duration::from_secs(3),
        TcpStream::connect("127.0.0.1:18086"),
    )
    .await
    .map_err(|_| "Local model connection timeout")?
    .map_err(|_| "Model unavailable")?;
    let (mut client, connection) = timeout(
        Duration::from_secs(5),
        http1::handshake(TokioIo::new(socket)),
    )
    .await
    .map_err(|_| "Local HTTP handshake timeout")?
    .map_err(|_| BAD)?;
    tokio::spawn(async move {
        let _ = connection.await;
    });
    let endpoint = match thinking {
        Thinking::Off => "/v1/chat/completions".to_owned(),
        Thinking::On => "/v1/chat/completions/thinking".to_owned(),
        Thinking::Capped(n) => format!("/v1/chat/completions/thinking/{n}"),
    };
    let request = Request::post(endpoint)
        .header("Host", "127.0.0.1:18086")
        .header("Authorization", format!("Bearer {key}"))
        .header("Content-Type", "application/json")
        .header("Connection", "close")
        .body(Full::new(Bytes::from(body.to_string())))
        .map_err(|_| BAD)?;
    let res = timeout(PREFILL_LIMIT, client.send_request(request))
        .await
        .map_err(|_| "Local model did not respond")?
        .map_err(|_| "Local model connection failed")?;
    if thinking != Thinking::Off && res.status() == 404 {
        return Err("Thinking requires the updated Fieldfare engine. Rebuild the M5 profile.");
    }
    if res.status() != 200 {
        return Err("Fieldfare rejected the request. Check model, key and context length");
    }
    let mut stream = res.into_body();
    let mut buffer = Vec::new();
    let mut usage = Value::Null;
    let mut timings = Value::Null;
    let mut finish = None;
    events.start().await?;
    while let Some(frame) = timeout(PREFILL_LIMIT, stream.frame())
        .await
        .map_err(|_| "Local model idle timeout")?
    {
        let Ok(bytes) = frame.map_err(|_| BAD)?.into_data() else {
            continue;
        };
        for segment in bytes.split_inclusive(|c| *c == b'\n') {
            buffer.extend_from_slice(segment);
            if buffer.len() > 262144 {
                return Err(BAD);
            }
            if buffer.last() != Some(&b'\n') {
                continue;
            }
            if let Some(data) = buffer.strip_prefix(b"data:") {
                let data = data.trim_ascii();
                if data == b"[DONE]" {
                    thinking.check(&timings)?;
                    if usage["completion_tokens"].as_u64() > body["max_tokens"].as_u64() {
                        return Err("Fieldfare exceeded the output budget");
                    }
                    return Ok((finish.ok_or(BAD)?, usage, timings));
                }
                let obj: Value = serde_json::from_slice(data).map_err(|_| BAD)?;
                if !obj["error"].is_null() {
                    return Err("Local model generation failed");
                }
                if obj["usage"].is_object() {
                    usage = obj["usage"].clone();
                }
                if obj["timings"].is_object() {
                    timings = obj["timings"].clone();
                }
                if let Some(choices) = obj["choices"].as_array() {
                    if choices.len() > 1 {
                        return Err(BAD);
                    }
                    if let Some(c) = choices.first() {
                        if let Some(piece) = c["delta"]["content"].as_str() {
                            if finish.is_some() && !piece.is_empty() {
                                return Err(BAD);
                            }
                            events.delta(piece).await?;
                            // Leaving stops the engine, which keeps the prompt in its cache.
                            if thinking == Thinking::Off
                                && let Some(cut) = events.repeated()
                            {
                                return Ok(cut);
                            }
                        }
                        if let Some(stop) = c["finish_reason"].as_str() {
                            finish = Some(stop.to_owned());
                        }
                    }
                }
            }
            buffer.clear();
        }
    }
    Err("Local model stream interrupted")
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn reserve_applies_only_to_tools_and_leaves_thinking_and_answer_space() {
        assert_eq!(Thinking::Off.first_limit(4096, false), 4096);
        assert_eq!(Thinking::Off.first_limit(4096, true), 3584);
        assert_eq!(Thinking::Capped(512).first_limit(1024, true), 896);
        assert_eq!(Thinking::Capped(512).first_limit(513, true), 513);
        assert_eq!(Thinking::On.first_limit(100, true), 100);
    }

    #[test]
    fn confirmations_share_the_cap_and_always_leave_output_space() {
        let mode = Thinking::Capped(512);
        assert_eq!(mode.confirmation(240, 400), Thinking::Capped(272));
        assert_eq!(mode.confirmation(240, 100), Thinking::Capped(99));
        assert_eq!(mode.confirmation(512, 400), Thinking::Off);
        assert_eq!(mode.confirmation(300, 2), Thinking::Off);
        assert_eq!(Thinking::On.confirmation(20, 10), Thinking::On);
    }

    #[test]
    fn capped_engine_must_prove_its_counters() {
        let mode = Thinking::Capped(512);
        for bad in [
            json!({}),
            json!({"reasoning_n":4}),
            json!({"reasoning_n":513,"reasoning_forced":false}),
            json!({"reasoning_n":20,"reasoning_forced":true}),
            json!({"reasoning_n":0,"reasoning_forced":false}),
        ] {
            assert!(mode.check(&bad).is_err());
        }
        assert!(
            mode.check(&json!({"reasoning_n":512,"reasoning_forced":true}))
                .is_ok()
        );
        assert!(
            mode.check(&json!({"reasoning_n":4,"reasoning_forced":false}))
                .is_ok()
        );
    }
}
