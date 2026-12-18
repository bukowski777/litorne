# Security boundaries

Litorne is experimental. Use a project with no credentials or private data when evaluating it.

## What runs where

Review `--backend` before use. The launcher script itself starts with your account’s normal file and network permissions, your real `HOME` and the temporary engine key. The example applies `engine.sb` only when it replaces itself with the Fieldfare server. A compromised launcher could act before that point.

| Component | Boundary |
| --- | --- |
| Fieldfare | A separate executable. The example pins its SHA-256, loads the configured files and accepts connections on `127.0.0.1:18086`. A replacement backend must provide its own confinement. |
| Rust bridge | Accepts direct loopback requests on `127.0.0.1:18087` and connects only to Fieldfare. It rejects browser-origin headers, unexpected hosts, compressed requests, missing keys and request bodies over 1 MiB. |
| Codex client | Uses a temporary home and model profile. Startup update checks, analytics, web search, hooks, plugins and secondary agents are disabled for the session. |
| Codex tools | Codex applies a per-client filesystem policy. Commands are read-only by default. An explicit `--workspace-write` allows changes in the current project. Command networking stays disabled. The bridge validates tool calls and never executes commands. |

The launcher generates distinct credentials for the engine and the client. A user-supplied `LITORNE_API_KEY` is needed only for `--serve` and `--connect`. Do not put keys in command arguments, screenshots, issue reports or shell history. Keep both ports private. Never expose them through a tunnel, proxy or port forward.

## Optional Fieldfare build

The [M5 recipe](optimizations/README.md) runs Git, a local tokenizer and SwiftPM under your normal account before the engine sandbox applies. Use a trusted checkout, toolchain and package caches. Check the patches, dependency lock, weights and resource bundles before activating a build. The builder checks the vocabulary digest during preparation. The runtime pin covers only the executable.

On 18 December 2026, an OSV check of the pinned Fieldfare dependencies flagged Swift Crypto 4.5.0 for [RSA key parsing](https://github.com/apple/swift-crypto/security/advisories/GHSA-8q93-f6xh-4f6f) and [VOPRF](https://github.com/apple/swift-crypto/security/advisories/GHSA-jwv7-rv4f-rff2), and SwiftNIO 2.99.0 for [WebSocket decoding](https://github.com/apple/swift-nio/security/advisories/GHSA-qcc5-f287-vgmq). The affected code is in `CryptoExtras` and `NIOWebSocket`. Neither product appeared in the release build outputs or server symbols on the test Mac. Recheck the dependency graph before changing products, platforms or build options. This check covers the tested server only.

## Opting into edits

Launch from a dedicated project directory. With `--workspace-write`, commands can create, overwrite and delete ordinary project files. Use version control or a backup. Review changes, including untracked files and any code or scripts that might run later. Quitting the client discards its permission settings. File changes persist.

Both profiles keep the system temporary roots read-only outside the workspace. They deny access to `.env`, `.env.*` and the `.ssh`, `.aws` and `.codex` directories inside the project. The project’s `.git` and `.agents` directories stay read-only. The launcher rejects the write flag on a server-only invocation. Clients of a shared server choose their permissions independently. [Test the boundary](docs/setup.md#verify-the-boundaries) on your version of macOS and Codex CLI.

## What remains possible

- The CLI process retains its normal operating-system rights. Its command sandbox permits some system and temporary paths. Read-only access is sufficient to disclose data. The profile denies common workspace paths such as `.env`, `.ssh`, `.aws` and `.codex`, but cannot recognize every secret.
- Prompt injection is possible through project files, instructions and tool output. Treat the response as untrusted. Custom clients must enforce their own permissions, argument checks and custom-tool grammars before execution.
- When prose precedes a proposed call, [format confirmation](docs/api.md#when-a-model-writes-an-introduction-before-a-tool-call) is another generation from the same model. It cannot grant permissions or substitute for human review.
- A malicious process under the same account could read process state or modify local files. The digest covers the server executable only. Use a separate macOS account when stronger isolation is needed.
- Apple has deprecated `sandbox-exec`. Check the profiles on your macOS release. Keep the launcher’s failure behavior intact if a sandbox is unavailable.
- The model’s answer about its hardware reflects the session instructions. Check the actual processes, files and sockets for an independent observation.

## Reporting a concern

Use [GitHub private vulnerability reporting](https://github.com/bukowski777/litorne/security/advisories/new) if enabled. If unavailable, open a public issue requesting a private channel without disclosing sensitive details. Include versions and a minimal reproduction with synthetic input only when using a private channel.
