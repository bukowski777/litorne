# Security boundaries

Litorne is experimental. Use a project with no credentials or private data when evaluating it.

## What runs where

Review `--backend` before use. The launcher script itself starts with your account’s normal file and network permissions, your real `HOME` and the temporary engine key. The example applies `engine.sb` only when it replaces itself with the Fieldfare server. A compromised launcher could act before that point.

| Component | Boundary |
| --- | --- |
| Fieldfare | A separate executable. The example pins its SHA-256, loads the configured files and accepts connections on `127.0.0.1:18086`. A replacement backend must provide its own confinement. |
| Rust bridge | Accepts direct loopback requests on `127.0.0.1:18087` and connects only to Fieldfare. It rejects browser-origin headers, unexpected hosts, compressed requests, missing keys and request bodies over 1 MiB. |
| Codex client | Uses a temporary home and model profile. The launcher disables approval requests and omits the skill catalog from the prompt. Startup update checks, analytics, web search, hooks, plugins and secondary agents are disabled for the session. |
| Codex tools | Codex applies a per-client filesystem policy. The prompt only sums it up in a few sentences. Commands are read-only by default. An explicit `--workspace-write` allows changes in the current project. Command networking stays disabled. The bridge validates tool calls and never executes commands. |

The launcher generates distinct credentials for the engine and the client. Supply the same `LITORNE_API_KEY` to `--serve`, `--connect` and the optional standalone `--reset-session` command. Do not put keys in command arguments, screenshots, issue reports or shell history. Keep both ports private. Never expose them through a tunnel, proxy or port forward.

Successive `--connect` clients can use the same path for a fresh temporary home. The path depends on a random session ID, the project directory and the permission mode. Each client must create its directory exclusively with mode 0700. After the client exits, the launcher moves the directory into its own scratch space for cleanup. A concurrent client, an occupied path (including a symlink), an older bridge or a shared temporary root causes a fallback to a random home. A forced termination can leave an occupied path. Restarting the bridge or resetting the session changes the scope without adopting or deleting the old directory.

## Experimental session reset

Anyone with the client key can reset the whole F server while it is idle. Use a single trusted client at a time and wait for it to exit, including any tool work. The session header is an identifier, never an access credential. The [standalone command](docs/api.md#experimental-session-reset) contacts the loopback bridge only. Fieldfare requires its own separate bearer key for reset. Reset does not run tools or change their permissions.

Reset invalidates state for subsequent inference. It does not erase physical buffers, logs, files, shell history or data held by a client. A disconnected request can still finish. If confirmation fails, treat session state as unknown and restart before using it again. Keep separate processes and credentials for different trust boundaries.

## Experimental declaration repair

The [optional Python check](docs/api.md#experimental-python-declaration-repair) runs in the launcher after a read-only JSON turn. It parses untrusted code without running it. It can submit one declaration and a function name to the authenticated loopback bridge. This request does not declare tools or send the file or module body. The option rejects MCP configurations, write mode and Thinking. Its JSON output contains a digest of the draft. Keep event streams private. Treat the returned code as untrusted even after a successful declaration check.

The additional [return check](docs/api.md#experimental-python-return-checks) can edit the body of the generated function. It uses only the captured command output and answer in memory. It starts no process, executes no generated code and sends no extra model request. The additional digest identifies the answer after the declaration step. A matching syntax tree only verifies the scope of the edit. Review the result before use.

## MCP permissions

The [Alexandrie shortcut](docs/setup.md#use-alexandrie-offline) authorizes only the selected ZIM tools of a single local executable. It resolves the account's home directory independently of `HOME`, checks ownership and permissions, rejects arguments and credential variables, and starts the server from `/` using the [Codex STDIO working directory](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/config/src/mcp_types.rs). Other MCP entries in the same file remain inactive. A missing or disabled library is an error. Use a reviewed launcher in a protected directory, outside the project. Its own sandbox must restrict access to the intended archives and block networking. Tool names alone cannot enforce read-only behavior.

Article contents, snippets and links are untrusted input. Verify the archive name, article path and date before relying on an answer. Avoid enabling write access when you only need to consult documents.

MCP is opt-in per client. The launcher marks the workspace untrusted in the temporary Codex profile so that a project configuration cannot add servers when the interactive client starts. Codex then ignores the project's `AGENTS.md` as well, so the launcher copies that single file into the profile. Treat the [configuration](docs/setup.md#connect-mcp-tools) as executable code. Keep it outside any workspace the model can modify. Both interactive and one-shot clients keep `approval_policy="never"`. The launcher sets native `approval_mode="approve"` only for explicitly allowed tools after exclusions. Server annotations do not confer permission. Only enable operations you would allow to run unattended, including repeated calls prompted by untrusted content.

The command sandbox and its network restrictions apply to shell commands. They do **not** confine STDIO servers or HTTP services. A local executable can read and modify files or use the network under your account. A remote endpoint receives tool arguments and authentication material. Even with local inference, the model may include project data in those arguments. Use separate low-privilege accounts and enforce restrictions at the server. Never depend on a read-only annotation or on prompt instructions for access control.

Use environment references for credentials. Their values enter the Codex process and are excluded from its shell environment. Trust every server and the local account. Neither the bridge nor the launcher can prevent an authorized service from returning secrets in descriptions, error messages or results. Codex displays tool traffic, including in JSON output. Treat transcripts as sensitive.

## Logs

No log is written by default. `--log DIR` appends to `bridge.log`, created with mode 0600. A missing `DIR` is created with mode 0700. The bridge records one JSON line per request with times, token counts and fixed error labels, never prompts, tool arguments, results or answers. The launcher discards raw engine stderr because it can include request data.

## Optional Fieldfare build

Use a separate engine process per trust boundary. The optional profile can keep one complete system turn, including developer instructions, as token IDs and private Metal KV buffers until the process exits. An exact prefix can be reused across connections to that process. The checkpoint is never serialized by the engine. Stop the engine to discard it. F also invalidates the checkpoint on a successful reset.

The [M5 recipe](optimizations/README.md) runs Git, a local tokenizer and SwiftPM under your normal account before the engine sandbox applies. Use a trusted checkout, toolchain and package caches. Check the patches, dependency lock, weights and resource bundles before activating a build. The builder checks the vocabulary digest during preparation. The runtime pin covers only the executable.

On 18 December 2026, an OSV check of the pinned Fieldfare dependencies flagged Swift Crypto 4.5.0 for [RSA key parsing](https://github.com/apple/swift-crypto/security/advisories/GHSA-8q93-f6xh-4f6f) and [VOPRF](https://github.com/apple/swift-crypto/security/advisories/GHSA-jwv7-rv4f-rff2), and SwiftNIO 2.99.0 for [WebSocket decoding](https://github.com/apple/swift-nio/security/advisories/GHSA-qcc5-f287-vgmq). The affected code is in `CryptoExtras` and `NIOWebSocket`. Neither product appeared in the release build outputs or server symbols on the test Mac. Recheck the dependency graph before changing products, platforms or build options. This check covers the tested server only.

The optional v0.6.0 build still uses the upstream SwiftNIO 2.99.0 lock. On 27 December 2026 an offline Trivy scan (database dated 26 December) reported two high-severity advisories and one medium-severity advisory for this dependency. All three are fixed in 2.100.0. The same scan reported no findings in the Rust lockfile. Litorne distributes source only. The optional engine binary and model weights are excluded.

- [CVE-2026-28980](https://github.com/apple/swift-nio/security/advisories/GHSA-rj37-6j9x-74q6) concerns NIOHTTP1 header decoding. The tested release server had no NIOHTTP1 symbols. Fieldfare uses Network.framework and its own [bounded parser](https://github.com/zw5/ane-fieldfare/blob/c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82/Sources/ANEFieldfareServerCore/HTTP/HTTPRequestParser.swift#L29-L39).
- [CVE-2026-43671](https://github.com/apple/swift-nio/security/advisories/GHSA-r3rc-9hpw-54v9) concerns oversized ByteBuffer indices and lengths. NIOCore and ByteBuffer symbols are present. The parser defaults to 32 KiB of headers and a 16 MiB body. These limits reduce exposure through HTTP. Symbol and source inspection cannot establish that all paths are safe.
- [CVE-2026-28970](https://github.com/apple/swift-nio/security/advisories/GHSA-cq87-8r7h-962v) concerns outbound HTTP request validation in NIOHTTP1. The v0.6.0 test server contained NIOCore symbols and no NIOHTTP1, NIOWebSocket or CryptoExtras symbols.

Keep the experimental build local. Update and retest the pinned engine dependencies before distributing a binary.

## Opting into edits

Launch from a dedicated project directory. With `--workspace-write`, commands can create, overwrite and delete ordinary project files. Use version control or a backup. Review changes, including untracked files and any code or scripts that might run later. Quitting the client discards its permission settings. File changes persist.

Both profiles keep the system temporary roots read-only outside the workspace. With `--workspace-write`, commands can also write to one private scratch directory inside the client's temporary home, because zsh needs a file for each here-document. It has mode 0700 and disappears with the client. They deny access to `.env`, `.env.*` and the `.ssh`, `.aws` and `.codex` directories inside the project. The project’s `.git` and `.agents` directories stay read-only. The launcher rejects the write flag on a server-only invocation. Clients of a shared server choose their permissions independently. [Test the boundary](docs/setup.md#verify-the-boundaries) on your version of macOS and Codex CLI.

## What remains possible

- The CLI process retains its normal operating-system rights. Its command sandbox permits some system and temporary paths. Read-only access is sufficient to disclose data. The profile denies common workspace paths such as `.env`, `.ssh`, `.aws` and `.codex`, but cannot recognize every secret.
- The bridge quotes tool output line by line and escapes call tags. Prompt injection through project files, instructions and tool output remains possible. Treat the response as untrusted. Custom clients must enforce their own permissions, argument checks and custom-tool grammars before execution.
- A valid proposal after prose or with a [missing opening delimiter](docs/api.md#missing-opening-delimiter) needs an identical standalone confirmation before dispatch. For [malformed calls or unknown tool names](docs/api.md#malformed-standalone-calls), the model can generate a fresh call from the original history. Both paths restore escaped Gemma markers in the arguments before enforcing schema, tool selection and permission checks. Neither grants permissions or substitutes for human review.
- A malicious process under the same account could read process state or modify local files. The digest covers the server executable only. Use a separate macOS account when stronger isolation is needed.
- Apple has deprecated `sandbox-exec`. Check the profiles on your macOS release. Keep the launcher’s failure behavior intact if a sandbox is unavailable.
- The model’s answer about its hardware reflects the session instructions. Check the actual processes, files and sockets for an independent observation.

## Reporting a concern

Use [GitHub private vulnerability reporting](https://github.com/bukowski777/litorne/security/advisories/new) if enabled. If unavailable, open a public issue requesting a private channel without disclosing sensitive details. Include versions and a minimal reproduction with synthetic input only when using a private channel.
