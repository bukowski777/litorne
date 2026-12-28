mod backend;
mod events;
mod markers;
mod request;
mod schema;
#[cfg(test)]
mod tests;
mod tools;

use backend::Thinking;
use events::Events;
use futures_util::stream;
use http_body_util::{BodyExt, Full, Limited, StreamBody, combinators::UnsyncBoxBody};
use hyper::{
    Request, Response, StatusCode,
    body::{Bytes, Frame, Incoming},
    header,
    server::conn::http1,
    service::service_fn,
};
use hyper_util::rt::{TokioIo, TokioTimer};
use request::MODEL;
use serde_json::{Value, json};
use std::{
    convert::Infallible,
    env,
    hash::{DefaultHasher, Hash, Hasher},
    process::ExitCode,
    sync::{Arc, Mutex, PoisonError},
    time::Instant,
};
use subtle::ConstantTimeEq;
use tokio::{
    net::TcpListener,
    sync::{Semaphore, mpsc},
    time::{Duration, timeout},
};

const ADDR: &str = "127.0.0.1:18087";
const MAX_BODY: usize = 1_048_576;
const GENERATION_LIMIT: Duration = Duration::from_secs(600);
type Body = UnsyncBoxBody<Bytes, Infallible>;

struct Local {
    bearer: String,
    upstream: String,
    session: Mutex<Session>,
    slot: Arc<Semaphore>,
}

struct Session {
    id: header::HeaderValue,
    // Codex session and tool rules of the last request, never its conversation. Two clients
    // may send the same key, so a hash up to the first user message completes it.
    rules: Option<((String, u64), String)>,
}

impl Local {
    fn session(&self) -> std::sync::MutexGuard<'_, Session> {
        self.session.lock().unwrap_or_else(PoisonError::into_inner)
    }
}

impl Session {
    fn new() -> Self {
        Self {
            id: events::id("session").parse().expect("ASCII session ID"),
            rules: None,
        }
    }

    fn translate(
        &mut self,
        data: &Value,
        budget: Option<u64>,
        read_only: bool,
    ) -> tools::Check<request::Plan> {
        let last = &mut self.rules;
        let input = &data["input"];
        let start = input
            .as_array()
            .and_then(|items| items.split_inclusive(|m| m["role"] == "user").next())
            .map_or_else(|| input.to_string(), |start| json!(start).to_string());
        let mut first = DefaultHasher::new();
        start.hash(&mut first);
        read_only.hash(&mut first);
        let session = data["prompt_cache_key"]
            .as_str()
            .map(|key| (key.to_owned(), first.finish()));
        let rules = last
            .as_ref()
            .filter(|(id, _)| session.as_ref() == Some(id))
            .map(|(_, rules)| rules.as_str());
        let plan = request::translate(data, budget, rules, read_only)?;
        if let Some(id) = session
            && plan.tools.active()
        {
            *last = Some((id, plan.tools.instructions()));
        }
        Ok(plan)
    }
}

fn read_key(key: &str) -> Option<String> {
    env::var(key)
        .ok()
        .filter(|v| (32..=128).contains(&v.len()) && v.bytes().all(|c| c.is_ascii_graphic()))
}

fn response(code: StatusCode, mime: &str, body: Body) -> Response<Body> {
    Response::builder()
        .status(code)
        .header(header::CONTENT_TYPE, mime)
        .header(header::CACHE_CONTROL, "no-store")
        .header(header::X_CONTENT_TYPE_OPTIONS, "nosniff")
        .header(header::CONNECTION, "close")
        .body(body)
        .expect("constant headers")
}

fn reply(code: StatusCode, obj: Value) -> Response<Body> {
    response(
        code,
        "application/json",
        Full::new(Bytes::from(obj.to_string())).boxed_unsync(),
    )
}

fn error(code: StatusCode, message: &'static str) -> Response<Body> {
    let kind = if code.is_server_error() {
        "server_error"
    } else {
        "invalid_request_error"
    };
    reply(code, json!({"error":{"type":kind,"message":message}}))
}

async fn route(local: Arc<Local>, req: Request<Incoming>) -> Response<Body> {
    use StatusCode as S;
    let headers = req.headers();
    if headers.contains_key(header::ORIGIN)
        || headers.contains_key("sec-fetch-site")
        || headers.get(header::HOST).is_none_or(|v| v != ADDR)
        || headers.get_all(header::HOST).iter().count() != 1
    {
        return error(S::FORBIDDEN, "Only direct loopback requests are accepted");
    }
    let valid_key = headers
        .get(header::AUTHORIZATION)
        .is_some_and(|v| bool::from(v.as_bytes().ct_eq(local.bearer.as_bytes())));
    if !valid_key || headers.get_all(header::AUTHORIZATION).iter().count() != 1 {
        return error(S::UNAUTHORIZED, "Missing or invalid local API key");
    }
    let reset = req.uri().path() == backend::RESET;
    let thinking = match (req.method().as_str(), req.uri().path()) {
        ("GET", "/health") => return reply(S::OK, json!({"status":"ok"})),
        ("GET", "/v1/models") => {
            let mut models = reply(
                S::OK,
                json!({"object":"list","data":[
            {"object":"model","id":MODEL,"created":0,"owned_by":"local"}]}),
            );
            models
                .headers_mut()
                .insert("x-litorne-session", local.session().id.clone());
            return models;
        }
        ("POST", "/v1/responses" | backend::RESET) => Thinking::Off,
        ("POST", "/v1/thinking/responses") => Thinking::On,
        ("POST", "/v1/thinking/512/responses") => Thinking::Capped(512),
        ("POST", "/v1/thinking/1024/responses") => Thinking::Capped(1024),
        ("POST", "/v1/thinking/2048/responses") => Thinking::Capped(2048),
        _ => return error(S::NOT_FOUND, "Unsupported path or method"),
    };
    if !headers
        .get(header::CONTENT_TYPE)
        .and_then(|v| v.to_str().ok())
        .is_some_and(|v| {
            v.split(';')
                .next()
                .unwrap_or("")
                .trim()
                .eq_ignore_ascii_case("application/json")
        })
        || headers.contains_key(header::CONTENT_ENCODING)
    {
        return error(S::UNSUPPORTED_MEDIA_TYPE, "Expected uncompressed JSON");
    }
    // A client preference for shell examples, never a grant of permissions.
    let read_only = headers.get("x-litorne-read-only").is_some_and(|v| v == "1");
    let bytes = match timeout(
        Duration::from_secs(10),
        Limited::new(req.into_body(), MAX_BODY).collect(),
    )
    .await
    {
        Ok(Ok(bytes)) => bytes.to_bytes(),
        Ok(Err(_)) => return error(S::PAYLOAD_TOO_LARGE, "Invalid body or body exceeds 1 MiB"),
        Err(_) => return error(S::REQUEST_TIMEOUT, "Request body timeout"),
    };
    let Ok(data) = serde_json::from_slice::<Value>(&bytes) else {
        return error(S::BAD_REQUEST, "Invalid JSON");
    };
    // Translation can cache tool rules. A refused request must never change
    // those rules while another request owns or resets the model.
    let Ok(permit) = local.slot.clone().try_acquire_owned() else {
        return error(S::TOO_MANY_REQUESTS, "Model busy");
    };
    if reset {
        if data != json!({}) {
            return error(S::BAD_REQUEST, "Expected an empty JSON object");
        }
        // Finish a started reset even if the caller disconnects during it.
        return tokio::spawn(async move {
            let _guard = permit;
            match timeout(
                Duration::from_secs(5),
                backend::reset_session(&local.upstream),
            )
            .await
            {
                Ok(Ok(())) => {
                    let fresh = Session::new();
                    let mut answer = reply(S::OK, json!({"status":"reset"}));
                    answer
                        .headers_mut()
                        .insert("x-litorne-session", fresh.id.clone());
                    *local.session() = fresh;
                    answer
                }
                Ok(Err(_)) => error(
                    S::BAD_GATEWAY,
                    "Fieldfare did not confirm the session reset",
                ),
                Err(_) => error(S::GATEWAY_TIMEOUT, "Session reset timeout"),
            }
        })
        .await
        .unwrap_or_else(|_| error(S::INTERNAL_SERVER_ERROR, "Session reset failed"));
    }
    let begin = Instant::now();
    let plan = match local
        .session()
        .translate(&data, thinking.budget(), read_only)
    {
        Ok(plan) => plan,
        Err(msg) => {
            Events::new(Default::default(), None).log(begin, thinking.label(), Some(msg));
            return error(S::BAD_REQUEST, msg);
        }
    };
    if !plan.stream {
        let _guard = permit;
        let mut events = Events::new(plan.tools, None);
        let result = timeout(
            GENERATION_LIMIT,
            backend::generate(&local.upstream, plan.body, &mut events, thinking),
        )
        .await;
        let (failure, answer) = match result {
            Ok(Ok(obj)) => (None, reply(S::OK, obj)),
            Ok(Err(msg)) => (Some(msg), error(S::BAD_GATEWAY, msg)),
            Err(_) => (
                Some("Model timeout"),
                error(S::GATEWAY_TIMEOUT, "Model timeout"),
            ),
        };
        events.log(begin, thinking.label(), failure);
        return answer;
    }
    let (tx, rx) = mpsc::channel::<String>(32);
    tokio::spawn(async move {
        let _guard = permit;
        let mut events = Events::new(plan.tools, Some(tx.clone()));
        let result = tokio::select! {
            _ = tx.closed() => Ok(Err("Client disconnected")),
            r = timeout(GENERATION_LIMIT,
                backend::generate(&local.upstream, plan.body, &mut events, thinking)) => r,
        };
        let failure = match result {
            Ok(Ok(_)) => None,
            Ok(Err(msg)) => Some(msg),
            Err(_) => Some("Model timeout"),
        };
        events.log(begin, thinking.label(), failure);
        let Some(message) = failure else { return };
        let _ = timeout(Duration::from_secs(2), events.failed(message)).await;
    });
    let stream = stream::unfold(rx, |mut rx| async move {
        rx.recv()
            .await
            .map(|frame| (Ok::<_, Infallible>(Frame::data(Bytes::from(frame))), rx))
    });
    response(
        S::OK,
        "text/event-stream; charset=utf-8",
        StreamBody::new(stream).boxed_unsync(),
    )
}

#[tokio::main(flavor = "current_thread")]
async fn main() -> ExitCode {
    let mut args = env::args_os().skip(1);
    if let Some(command) = args.next() {
        if command != "--reset-session" || args.next().is_some() {
            eprintln!("Usage: litorne [--reset-session]");
            return ExitCode::FAILURE;
        }
        let Some(key) = read_key("LITORNE_API_KEY") else {
            eprintln!("Set LITORNE_API_KEY to the key of your dedicated local server.");
            return ExitCode::FAILURE;
        };
        match timeout(Duration::from_secs(8), backend::reset_command(&key)).await {
            Ok(Ok(())) => {
                println!("Session reset.");
                return ExitCode::SUCCESS;
            }
            Ok(Err(message)) => eprintln!("{message}"),
            Err(_) => eprintln!("Session reset timeout."),
        }
        return ExitCode::FAILURE;
    }
    let keys = read_key("LITORNE_API_KEY").zip(read_key("ANE_FIELDFARE_API_KEY"));
    let Some((client, upstream)) = keys.filter(|(a, b)| a != b) else {
        eprintln!("Set two different random API keys of 32 to 128 printable ASCII characters.");
        return ExitCode::FAILURE;
    };
    let local = Arc::new(Local {
        bearer: format!("Bearer {client}"),
        upstream,
        session: Mutex::new(Session::new()),
        slot: Arc::new(Semaphore::new(1)),
    });
    let Ok(listener) = TcpListener::bind(ADDR).await else {
        eprintln!("Cannot listen on {ADDR}.");
        return ExitCode::FAILURE;
    };
    let connections = Arc::new(Semaphore::new(16));
    while let Ok((socket, _)) = listener.accept().await {
        let Ok(guard) = connections.clone().try_acquire_owned() else {
            continue;
        };
        let local = local.clone();
        let _ = socket.set_nodelay(true);
        tokio::spawn(async move {
            let _guard = guard;
            let service = service_fn(move |req| {
                let local = local.clone();
                async move { Ok::<_, Infallible>(route(local, req).await) }
            });
            let mut http = http1::Builder::new();
            http.timer(TokioTimer::new())
                .header_read_timeout(Duration::from_secs(8))
                .max_buf_size(32768)
                .keep_alive(false);
            let _ = timeout(
                Duration::from_secs(630),
                http.serve_connection(TokioIo::new(socket), service),
            )
            .await;
        });
    }
    ExitCode::FAILURE
}
