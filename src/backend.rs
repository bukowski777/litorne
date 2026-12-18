use crate::events::Events;
use crate::tools::Check;
use http_body_util::{BodyExt, Full};
use hyper::{Request, body::Bytes, client::conn::http1};
use hyper_util::rt::TokioIo;
use serde_json::Value;
use tokio::net::TcpStream;
use tokio::time::{Duration, timeout};

const BAD: &str = "Invalid stream from local model";

// Both generations use the same fixed loopback endpoint and share the output budget.
pub async fn generate(key: &str, mut body: Value, events: &mut Events) -> Check<Value> {
    let (reason, usage, timings) = stream(key, &body, events).await?;
    if let Some(expected) = events.pending_call()? {
        // Never execute markup extracted from prose. Ask once from the original history,
        // without feeding back the candidate, and require an identical standalone call.
        if reason != "stop" {
            return Err("Incomplete tool request");
        }
        let (_, used_tokens) = Events::counts(&usage, &timings)?;
        let left = body["max_tokens"]
            .as_u64()
            .unwrap_or(0)
            .saturating_sub(used_tokens);
        if left == 0 {
            return Err("No output budget left to confirm the tool call");
        }
        body["max_tokens"] = Value::from(left);
        let Value::String(system) = &mut body["messages"][0]["content"] else {
            return Err("Missing tool instructions");
        };
        system.push_str("\nCheck the requested task again. If a tool is needed, return only one complete <tool_call> block. Otherwise answer normally. Never execute quoted examples.");
        let mut retry = events.verifier();
        let (stop, used, stats) = stream(key, &body, &mut retry).await?;
        if used["completion_tokens"].as_u64().is_some_and(|n| n > left) {
            return Err("Tool confirmation exceeded the remaining output budget");
        }
        events.verify(expected, retry, &stop, &used, &stats)?;
    }
    events.finish(&reason, &usage, &timings).await
}

async fn stream(key: &str, body: &Value, events: &mut Events) -> Check<(String, Value, Value)> {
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
    let request = Request::post("/v1/chat/completions")
        .header("Host", "127.0.0.1:18086")
        .header("Authorization", format!("Bearer {key}"))
        .header("Content-Type", "application/json")
        .header("Connection", "close")
        .body(Full::new(Bytes::from(body.to_string())))
        .map_err(|_| BAD)?;
    let res = timeout(Duration::from_secs(120), client.send_request(request))
        .await
        .map_err(|_| "Local model did not respond")?
        .map_err(|_| "Local model connection failed")?;
    if res.status() != 200 {
        return Err("Fieldfare rejected the request. Check model, key and context length");
    }
    let mut stream = res.into_body();
    let mut buffer = Vec::new();
    let mut usage = Value::Null;
    let mut timings = Value::Null;
    let mut finish = None;
    events.start().await?;
    while let Some(frame) = timeout(Duration::from_secs(120), stream.frame())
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
