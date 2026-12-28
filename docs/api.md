# Local API

[← Litorne](../README.md) · [Setup](setup.md) · [Security boundaries](../SECURITY.md)

Start the server in a terminal after building Litorne and linking Fieldfare. Use a fresh key, keep it out of logs, and leave the launcher running. The example uses a subshell so the key disappears when it exits.

```sh
(
  set -eu
  export LITORNE_API_KEY="$(/usr/bin/openssl rand -hex 32)"
  ./launch.py --backend ./examples/fieldfare --serve &
  server=$!
  trap 'kill -TERM "$server" 2>/dev/null || true; wait "$server" 2>/dev/null || true' EXIT
  request() {
    printf 'Authorization: Bearer %s\n' "$LITORNE_API_KEY" |
      curl --noproxy '*' -fsS -H @- "$@"
  }
  until request --max-time 2 http://127.0.0.1:18087/health 2>/dev/null
  do
    kill -0 "$server" 2>/dev/null || exit 1
    sleep 1
  done
  request -N -H 'Content-Type: application/json' \
    -d '{"model":"gemma-4-26b-a4b-it","input":"Write a haiku about a thrush.","max_output_tokens":128,"stream":true,"store":false}' \
    http://127.0.0.1:18087/v1/responses
)
```

For a warm Codex client, replace the final `request -N` command and its continuation lines with `./launch.py --connect 'What does this project do?'`. Add `--json` before the prompt for JSONL events from Codex. Each invocation starts a new conversation.

## Optional Alexandrie client

Add [`--alexandrie`](setup.md#use-alexandrie-offline) to one interactive or one-shot client. The server and subsequent clients keep their own settings. For machine-readable evidence, use `--json` and check for a completed `mcp_tool_call` whose `server` is `alexandrie`. Inspect the tool name, arguments, status and result. Keep event streams private. They may include local paths, archive content and metadata.

## Experimental session reset

Use the [F build](../optimizations/README.md#explicit-session-reset) and a dedicated server. From the same checkout and shell as the example above, after the server is ready and the previous client has exited, run the following command before starting an independent client.

```sh
./target/release/litorne --reset-session
```

The command reads `LITORNE_API_KEY` from the environment, checks the current session, sends an authenticated `POST /v1/session/reset` with `Content-Type: application/json` and body `{}`, then verifies the new `X-Litorne-Session` with `GET /v1/models`. It prints `Session reset.` and exits successfully only after confirmation. The HTTP success response is `200` with `{"status":"reset"}` and the new session header. Reset sends no prompt and starts no generation.

The model stays loaded. F discards the live prefix and system checkpoint, resets the target and draft positions and restores both initial token lists. The bridge clears its cached tool instructions and rotates the ID after the engine confirms the operation. Ordinary requests within a session retain their cache. A new Codex client can still send previous messages or project instructions explicitly.

Only reset **between clients**. A tool call and its follow-up can be separate requests. An idle bridge does not mean the client has finished. The bridge refuses an in-flight generation or reset with `429`. Wait for the client to exit before retrying. An older bridge may return `404`. A missing engine acknowledgement produces `502`, and the bridge returns `504` on timeout. On an uncertain outcome, stop and restart the dedicated server before relying on a new session. See the [security boundaries](../SECURITY.md#experimental-session-reset).

## Experimental Python declaration repair

The optional `--repair-python` flag applies to one read-only `--json` prompt. It requires the default mode with MCP and Thinking off. Use it with a local server as above or replace `--connect` with `--backend /path/to/fieldfare`. Use the [fixed-cost build](../optimizations/README.md#experimental-dflash-scheduling) to reproduce the C+D configuration.

```sh
./launch.py --connect --json --repair-python \
  'Run exactly cat request.md once. Return one Python 3.9 code block. No other tools or file changes.'
```

In this example, the file can start with `Implement select_title(titles).` Specify Python 3.9 in the prompt. The launcher checks that the only command was the exact literal `cat` of the requested simple filename ending in `.txt` or `.md`. It uses the command output already in the JSON events. It does not reopen the file.

The check handles a single explicit signature and one module-level function with a one-line declaration and plain positional parameters. Ambiguous requests, syntax errors, decorators, default values, recursive renames and complex signatures are outside its scope. It parses Python without importing or executing the module.

The current revision (D2) copies an unambiguous name from the request locally. It asks the same model for a new declaration only for an evaluated union annotation with `|`. The only task data in that request are the requested name and the declaration with that name. This stateless request uses `/v1/responses`, no tools, at most 128 output tokens and a 10-second socket timeout. If both changes are needed, either both pass validation or the whole draft is retained. The earlier D1 client at `997c478` asked the model for both kinds of changes.

The candidate must match the syntax tree for exactly the requested rename and quotation of affected annotations. The body stays byte-for-byte unchanged. Quoting defers evaluation under Python 3.9. Calls can work while later `typing.get_type_hints()` evaluation still raises `TypeError`. A successful edit does not certify the algorithm.

For Python 3.9 prompts, this option buffers the JSONL turn until completion. Failed clients and turns over 1 MiB pass through without repair. Eligible turns expose `litorne_repair` on the final `turn.completed` event. Its `status` is `unchanged`, `applied`, `rejected` or `error`. The event includes `before_sha256` and `elapsed_ms`. An attempted correction includes `reason` (`name`, `union` or `both`) and, in D2, `method` (`local` or `gemma`).

Only an applied correction replaces the final message. The usage counters include reported repair tokens, even for rejected proposals. A transport failure may leave these extra counters unavailable. The default launcher and direct HTTP clients keep their existing behavior.

## Experimental Python return checks

Use `--repair-returns` with `--repair-python` to check two specific shapes **after** the declaration step. The same read-only restrictions and Python 3.9 prompt requirement apply. The option is off by default.

```sh
./launch.py --connect --json --repair-python --repair-returns \
  'Run exactly cat request.md once. Return one Python 3.9 code block. No other tools or file changes.'
```

For example, the file could say `Write summarize(steps, labels). Return {"changes": list of dictionaries}. Each entry maps each label to its count in that step.` The client looks for a single explicit output field, a simple function signature, a local list and an unambiguous append site.

- For a list of objects, a projection such as `[d[k] for k in keys]` discards the keys of a local dictionary. The edit keeps them with `{k: d[k] for k in keys}`.
- For cumulative counts in a named input order, a fresh zero vector appended for every input group yields nested lists. The edit initializes one vector before the group loop, reuses it and removes the append. Only a narrow pattern of indexed unit increments qualifies.

The client parses the result again and compares its syntax tree with the intended change. It never imports, runs or tests the generated code. This check can change the function body. It adds no model or tool call. It can miss valid descriptions or misinterpret a requirement. Comments and annotations can still describe the earlier behavior. Inspect the result and test it separately.

On an eligible turn, `turn.completed.litorne_returns` includes the digest `before_sha256` of the answer **after D2**, the local `elapsed_ms` and a `status` of `unchanged`, `applied` or `error`. Only applied edits carry a `reason` of `objects` or `counts`. On an unsupported pattern or a check error the client keeps the D2 answer. The separate `litorne_repair` object still describes the declaration step. The timing for E excludes module loading. The full client time in the benchmark includes it.

## Contract

All routes require `Authorization: Bearer <key>` and the literal host `127.0.0.1:18087`. There is no browser API. Use a direct loopback connection without a proxy.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Bridge liveness |
| GET | `/v1/models` | The single supported model |
| POST | `/v1/session/reset` | Experimental F. Start a new logical session on an idle server |
| POST | `/v1/responses` | A text turn or tool call |
| POST | `/v1/thinking/responses` | The same request with native Gemma Thinking (v0.3.0) |
| POST | `/v1/thinking/{cap}/responses` | Experimental capped Thinking. Replace `{cap}` with `512`, `1024` or `2048` |

For a warm client, run `./launch.py --connect --thinking` or add a prompt after the flag. Choose the mode per client, leaving `--serve` unchanged. The Thinking route requires the [updated engine](../optimizations/README.md) and bridge. An older engine returns an error. The model ID, access checks and tool permissions stay the same.

Use `./launch.py --connect --thinking-budget 512` for a capped session. The cap includes Gemma's channel markers. Set `max_output_tokens` above the cap so the answer has room to start. An earlier natural close leaves all unused tokens available. The final response reports `timings.reasoning_n` and `timings.reasoning_forced`. A forced close means the engine inserted a channel boundary. It does not guarantee a complete answer.

The first generation and any tool confirmation or retry share both limits. When fewer than four hidden tokens fit, the second pass runs in normal mode. A subsequent Responses request starts a new budget. The bridge checks the engine counters before completing the response or releasing a tool call. Streaming clients should check the terminal event before using any partial text.

With tools enabled, Litorne subtracts the configured thinking cap from the output limit to size a reserve. It takes one quarter of that remainder, rounded down, up to 512 tokens. If that would leave fewer than 32 tokens in reserve, it sets aside nothing. With the default limit of 8,192 and any supported cap, the first pass can spend 7,680 tokens including reasoning, even if it ends up answering in prose. A second pass may use everything the first pass left unspent. Requests without tools or with `tool_choice: "none"` keep the full first-pass limit.

Every route guards against repeated shell calls. If the last two consecutive serial calls to `exec_command`, `shell_command` or `shell` had matching arguments and identical results, ignoring the chunk ID and wall time that Codex adds, the bridge asks for a different action. A third identical call is never sent to the client. The work is often done by then, so the bridge asks once for a plain-text answer instead. It adds a line that says why the turn stopped, because the model may overstate what it did. The turn fails if the model still calls a tool, or if `tool_choice` requires a call. A cycle of two or three commands seen twice in a row with the same results is treated the same way. A new user message resets the check. Calls to `write_stdin` remain available. No history is kept on the server.

The engine removes the private channel before sending text to the bridge. Only the final answer can request a tool. Hidden tokens, including the channel delimiters, count toward `max_output_tokens` and appear in `usage.output_tokens_details.reasoning_tokens` across both passes. If the budget runs out before an answer, the request fails. Keep private reasoning out of the history. Switching modes changes the prompt prefix and can reduce cache reuse.

File contents can include Gemma control markers such as `<mask>` or `<|turn>`. The bridge inserts a zero-width space (U+200B) after the opening `<` of each reserved marker in the copy sent to Fieldfare. This applies to every message, including tool descriptions and results. The source file and the client's history stay unchanged.

When Gemma copies such a marker into function arguments or custom tool input, Litorne removes that space after JSON decoding and before validation, comparison and dispatch. It preserves unrelated zero-width spaces. An intentional U+200B in that exact position in a reserved marker is indistinguishable from the bridge's escape. Ordinary answer text is unchanged.

Starting with v0.2.1, authenticated `GET /v1/models` responses include an optional `X-Litorne-Session` header. This random identifier stays constant until a bridge restart or a successful [session reset](#experimental-session-reset). It grants no access. The launcher uses it to scope the temporary path for sequential `--connect` clients. Standalone launches start a fresh engine and an isolated client as before.

- Send a JSON object of at most 1 MiB. The model ID is `gemma-4-26b-a4b-it`. Use `input` as a string or message list. System and developer messages are merged into one system message in encounter order. The tool rules follow the first of them, so put your constant instructions there and anything that changes, such as a date or a folder, in a later one. Fieldfare then reuses the longest possible prefix. API clients supply their own instructions. The Codex model catalog is client-side.
- Set `store` to `false`. Temperature is zero. `max_output_tokens` defaults to 8,192 and accepts 1 through 16,384, subject to the model context. One request generates at a time.
- `stream: true` yields server-sent events with sequence numbers. Check for `response.completed`, `response.incomplete` or `response.failed`. A closed connection alone is insufficient. Non-streaming mode returns a JSON object. The optional `timings` extension contains numeric Fieldfare counters.
- Conversations are stateless. Send the history, previously used tool definitions, returned `function_call` item and a `function_call_output` with the matching `call_id`. Custom tools use `custom_tool_call` and `custom_tool_call_output`. Stored response IDs, WebSockets and background jobs are unsupported. The bridge keeps the most recent tool rules in memory. Reuse requires a matching `prompt_cache_key`, shell mode and messages through the first user turn. When Codex summarizes a long session, it sends those messages again without declaring any tools. Keeping the same rules in the prompt spares Fieldfare from reading the whole conversation again. The reply cannot call a tool.

`usage.input_tokens` counts the entire prompt. Its `input_tokens_details.cached_tokens` field counts the prefix reused by Fieldfare. When available, `timings.cache_n` and `timings.prompt_n` count reused and newly processed tokens respectively. If only `prompt_n` is available the bridge infers the cached count by subtraction. If neither counter is present it reports zero reuse. Inconsistent counts fail the request. For tool confirmation, the bridge sums each counter across both generations.

The [optional M5 profile](../optimizations/README.md) can also restore the first eligible system turn after a long request has overwritten the sliding cache. This counts as prefix reuse. The client must still send the entire history. Use one engine per trust boundary.

## Tools

A client can declare a function with a JSON object schema. The snippet below uses an example client-side tool.

```json
{
  "model": "gemma-4-26b-a4b-it",
  "input": "Look up record 3.",
  "store": false,
  "tool_choice": "required",
  "tools": [{
    "type": "function",
    "name": "lookup",
    "parameters": {
      "type": "object",
      "properties": { "n": { "type": "integer" } },
      "required": ["n"],
      "additionalProperties": false
    }
  }]
}
```

### MCP functions

Codex owns transport, authentication, discovery, authorization and execution. Each request carries its own catalog. The bridge accepts functions inside declared `namespace` entries named `mcp__SERVER`. Other managed namespaces stay hidden. The server suffix uses 1–64 ASCII letters, digits, underscores or hyphens. [MCP names](https://modelcontextprotocol.io/specification/latest/server/tools#tool-names) may also contain dots and run to 128 characters. The existing limit of 128 entries also applies to the combined function and custom tool catalog.

The model sees `mcp__documentation.search.v2`. The bridge looks up that exact identifier and emits a `function_call` with separate `namespace: "mcp__documentation"` and `name: "search.v2"`. Use these two fields for a named function selector and replay the returned item unchanged. Supply the actual result or error in a `function_call_output` with the matching `call_id`. Results are quoted as untrusted user data. Structured values are rendered as JSON, unsupported media parts are marked as omitted and text after 32 KiB is replaced with a truncation notice. The serial repetition guard also covers MCP functions, distinguishing servers and arguments.

Next to a shell tool, the instructions ask for the name followed by its arguments, because Gemma drops the JSON envelope beside raw commands:

```text
<tool_call>
mcp__documentation.search.v2{"query":"lavender"}
</tool_call>
```

The arguments must be valid JSON. A call that starts with `mcp__` never reaches the shell, even when it is malformed. The form with `name` and `arguments` is still accepted, and it is the one requested when no shell tool is available.

The model receives compact JSON with blank description lines and schema titles and examples removed. Trailing paragraphs shared verbatim by every enabled function on a server can appear once for that server. Validation uses the original schema. The bridge requires object parameters and supports properties, required fields, additional properties, arrays and items, types including nullable unions, enums, constants, numeric minima and maxima, string and array length bounds, `anyOf`, `oneOf`, `allOf` and acyclic local `#/$defs/NAME` references. Defaults are annotations and never fill in arguments. Validation has a depth limit of 16, up to 32 alternatives per combinator and 4096 schema visits per check. Remote or file references, `pattern` and unknown keywords exclude the affected MCP function. The prompt identifies incompatible functions when other tools remain. A required unavailable selection fails. Server readiness and schema compatibility are separate checks. Numeric comparisons use signed or unsigned 64-bit integers and double precision for floating-point JSON numbers. Use strings when exact decimal digits matter.

The bridge removes JSON whitespace outside strings from valid `mcp__alexandrie.zim_search` results before applying the 32,768-byte limit. For cross-archive results a fixed hint distinguishes each article path from the archive name. The model still receives the result as quoted, untrusted data. Codex keeps the original response.

For `mcp__alexandrie`, Gemma sees the opening paragraph of each tool description and the argument schemas. The model's copy of a server-wide `zim_health` result keeps the status, checks, warnings and archive paths while dropping detailed configuration, cache telemetry and per-file size and time fields. Codex retains the complete result, and archive-specific validation, errors and unrecognized results follow the usual replay rules.

### Raw shell commands

The launcher sends `X-Litorne-Read-Only: 1` with each read-only client request. The bridge uses a read example and omits editing advice. After a successful `cat FILE` with a simple path and the usual Codex header, it labels the quoted result as untrusted file contents. A first line such as `Output:` stays part of the file. The bridge asks Gemma to answer in the requested format if it has enough information. Options, glob patterns and pipelines keep the usual command record. Codex keeps the full command record. Errors, truncated reads, unexpected headers and required tool calls retain their status information. Another read remains possible. Summary requests can only reuse tool instructions from the same mode. Clients that omit the header retain the existing guidance.

The header selects guidance and how to report repeated text. Codex enforces the command sandbox. An API caller that executes tools must enforce its own permissions.

Gemma often forgets to escape long commands inside JSON. When `exec_command` or `shell_command` is available, the instructions ask for the command as is. For example, a read-only call can look like this.

```text
<tool_call>
cat notes.txt
</tool_call>
```

The bridge turns it into the usual function call, with the command as its only argument. Schema, permission and repetition checks apply to both formats, and JSON calls are still accepted. Past calls are replayed in the format that the instructions ask for. The bridge quotes each line of untrusted tool output with `> ` and escapes tool-call tags in the rendered copy. Only a shell status header can report a running session.

In read-only mode, a raw command starting with `exec_command` or `shell_command` followed by whitespace, such as `exec_command cat notes.txt`, is ambiguous. Litorne asks for one fresh call without the label. It never runs the malformed command or silently strips that prefix. The existing shorthand with the selected tool name on a line of its own ending in LF still works. To invoke a program literally named `exec_command` or `shell_command`, use an explicit JSON call.

Two rules keep long shell results from filling the context:

- `tee` prints the file it writes. When a result repeats a here-document of ten lines or more, that copy becomes `[done: tee printed the 84 lines of the command]`, or `[same 84 lines as in the command]` when the command failed. The comparison is exact, so errors, expanded variables and any other output stay visible.
- A result is shown whole, or as a short extract of about 1,000 tokens from each end. The extract replaces a result that exceeds 10,000 Codex tokens or roughly half of the context, and one over 3,000 tokens that would leave too little room for the next reply. The bridge then suggests `grep -n`. Outside read-only mode, it also suggests a targeted Python edit when the whole file cannot fit in one reply.

Gemma sometimes starts to write such a file again anyway, which would lose a part of it. If it has read the file with `cat FILE`, the engine stops at `tee FILE <<` or `cat > FILE <<`, before any text. The bridge then asks for a targeted change, unless you wanted a short file instead. The second reply is free, so this is a reminder, not a lock. An answer that only quotes such a command ends with an error rather than looking complete. It does not cover other ways to write a file, it is off with Thinking, and it forgets the files read before Codex summarized the session.

Gemma can also write over a file that it has not read, and invent its content. When a listing such as `ls` or `find` showed the file and no other command has named it, the bridge does not send `tee FILE <<` or `cat > FILE <<`. It asks Gemma to read the file first. The second reply is free here too.

If the model writes several raw commands at once, only the first complete one is returned. The others are dropped, since they were written before any result. The [M5 engine profile](../optimizations/README.md) stops after the first call instead of writing on, when the reply starts with that call. It does not when the conversation already quotes this format or when Thinking is on. Older engines ignore that option. Tags inside a here-document, between quotes or in a comment are text. When the engine stops at one of them, the bridge asks for the command again without that option. If generation hits the output limit, only an explicitly closed first raw call followed by a cut call can be returned from that pass.

An opening `{` is reserved for JSON. For shell groups that start with `{` or ambiguous shell syntax, use a JSON function call with a `cmd` or `command` argument.

When `exec_command` is declared, `write_stdin` is offered only after a result reports a running session, because Gemma otherwise uses it to write files.

Litorne returns at most one validated call per turn. The caller must enforce authorization, validate arguments and execute the function. `tool_choice` supports `auto`, `none`, `required` and a named tool. Declared tools disabled by the selector and privilege overrides fail without a retry. With `none`, markup stays literal.

### Malformed standalone calls

Raw line breaks and other control characters inside JSON strings are escaped before parsing. Multiple blocks, otherwise invalid JSON, a schema mismatch or an incomplete call can trigger one new generation. This also applies after an introduction. If the model proposes an unknown tool, the diagnostic lists only enabled names. The retry receives the original history and the diagnostic without the rejected output. When a shell tool is available, the diagnostic also asks for a raw command. Only a complete, independently validated standalone call can reach the client. A second failure or an exhausted output budget ends the request. Invalid client history and interrupted HTTP streams do not trigger this retry.

When the first pass reaches its output limit during a call, Litorne tells the model how many tokens remain. With a read-only shell it suggests smaller chunks for tools that support them. Otherwise it asks the model to split large writes into small chunks. The client must execute each accepted call and return its result before the next request. The bridge never writes partial arguments to disk or schedules additional calls on its own.

The bridge makes at most one extra generation per request. A retry, confirmation or repeated-command warning goes at the end of the last user message so the original prompt remains a common prefix. Usage totals include both generations and `timings.model_requests` is 2 when a second pass succeeds.

### Repeated text

Gemma sometimes repeats one passage until the output limit, which takes about a minute. When the last 2,400 bytes of a reply repeat a passage of up to 800 bytes, the bridge stops reading and the engine stops writing. A complete first call is kept, under the same checks as any other. If the call was cut, the bridge asks for a shorter command. With a read-only shell, a plain-text loop fails the request (HTTP 502, or `response.failed` in a stream). Discard any partial answer. Other clients still receive a note at the end of the text. Token counts for the stopped pass are estimates, and its input tokens count as zero. This is off with Thinking. A second loop in a row ends the turn with an error. The match is exact, so a loop with small differences still runs to the limit. A file with more than about 2,400 bytes of identical lines counts as a loop.

### When a model writes an introduction before a tool call

In automatic mode, a valid trailing call on its own line after prose needs confirmation, even after a colon such as in “Je lis le fichier :”. Litorne holds back the markup and requests a separate generation from the original history, without adding the proposed call to it. Only a matching standalone result with the same validated name and arguments can become a call. A different call, a second mixed response or an invalid confirmation fails the response. Inline examples, fenced blocks and explicit labels such as `Example:` or `Exemple :` stay as text.

In automatic mode with a read-only shell, a single valid shell command between an introduction and more prose stays in the answer. Litorne adds a note that it did not send the command for execution. Asking the model to repair this example could turn it into a real call. This exception does not cover multiple calls, other tools or required calls.

If the confirmation is a normal text answer, the turn completes with just the introduction the client already saw. Neither the proposed call nor the second answer is displayed. This fallback requires visible text from the first pass.

On confirmation, the response contains the introductory message at output index 0 and the call at index 1. Clients should examine the entire output list. A confirmation can add latency. Litorne never schedules background work after the turn ends.

### Missing opening delimiter

Gemma can emit a standalone block starting with `<tool_call{` instead of `<tool_call>{`. The bridge holds that candidate back, checks its JSON, closing tag, declared tool and permissions, then requests one independent confirmation from the original history. Only a correctly formatted standalone call matching the validated candidate can reach the client. A second malformed block or different arguments fail the response. The confirmed call appears once at index 0. Both generations share the same token budget and count toward usage. With `tool_choice: "none"`, the text stays literal.

Custom grammars remain the caller's responsibility. The [HTTP tests](../tests/protocol.py) demonstrate a full call and result exchange, invalid arguments and interrupted streams.
