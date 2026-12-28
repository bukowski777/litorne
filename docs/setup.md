# Set up Fieldfare

[← Litorne](../README.md) · [API](api.md) · [Security](../SECURITY.md)

Litorne connects to an existing **ANE Fieldfare** build. Review the [upstream sources and licenses](../UPSTREAM.md) and build only software you trust. No installer in this repository downloads models or executes remote scripts.

## What you need

- A Mac with Apple Silicon, Metal, `/usr/bin/python3` and `/usr/bin/sandbox-exec`. The latter is deprecated. The example fails if macOS cannot apply the profile.
- Rust with Cargo and a [Codex CLI installation](https://github.com/openai/codex) at `/opt/homebrew/bin/codex` for interactive use. Server-only mode works without Codex.
- The [Fieldfare server](https://github.com/zw5/ane-fieldfare#openai-compatible-server) built with its adjacent Swift resource bundles, the Gemma 4 26B-A4B IT 4-bit checkpoint in `.gturbo` format and the matching DFlash checkpoint.

Follow the [Fieldfare setup instructions](https://github.com/zw5/ane-fieldfare#quick-start) to build the server and prepare the weights. Complete the first DFlash conversion with the upstream tooling before launching Litorne. The example expects an existing `fieldfare-dflash-int4.bin` and gives the engine read-only access to the checkpoint directory.

To reproduce the benchmark configuration, [build the optional M5 profile](../optimizations/README.md) before linking the server. Use the resulting `server` path in the block below and keep `model` and `drafter` pointed at your original checkpoints. The standard build needs no extra Python packages.

## Link your installation

Run these commands from the Litorne checkout. Replace the first line with the absolute path of your trusted Fieldfare checkout. The paths below match the upstream directory layout. Keep the executable alongside its resource bundles.

```sh
fieldfare="/absolute/path/to/ane-fieldfare"
runtime="$HOME/.local/share/litorne"
server="$fieldfare/.build/swift-hotpath/release/ANEFieldfareServer"
model="$fieldfare/checkpoints/gturbo/gemma4.gturbo"
drafter="$fieldfare/checkpoints/dflash/gemma-4-26B-A4B-it-DFlash"

(
  set -eu
  umask 077
  test -x "$server"
  test -d "$model"
  test -f "$drafter/fieldfare-dflash-int4.bin"
  mkdir -p "$HOME/.local/share"
  mkdir "$runtime"
  ln -s "$server" "$runtime/server"
  ln -s "$model" "$runtime/gemma4.gturbo"
  ln -s "$drafter" "$runtime/dflash"
  /usr/bin/shasum -a 256 "$server" | cut -d ' ' -f 1 > "$runtime/server.sha256"
  ./examples/fieldfare --check
)
```

This one-time setup stops if the runtime directory already exists. Inspect the links before making changes. The SHA-256 pin helps detect later changes to the executable. It cannot establish the origin of the first build. Verify the source, dependencies, resources and weights independently.

## Start a session

```sh
./launch.py --backend ./examples/fieldfare
```

To work in a different directory, use absolute paths for both the launcher and the backend. The folder you start from becomes the Codex workspace.

Put your project rules in an `AGENTS.md` file in that folder. Litorne gives Codex a copy when the session starts, up to 32 KiB. `AGENTS.override.md` takes precedence. Litorne checks these two names in the start folder and follows links to ordinary Markdown files in the project. It skips links to protected paths or to files outside the project.

The launcher reads the Apple chip name for the temporary model catalog. If it cannot identify the chip, the catalog says *Apple Silicon*. The model family, quantization and use of DFlash come from the reference profile. Edit [gemma4.json](../gemma4.json) if your setup differs. Restart Codex to reload the profile.

## Use Alexandrie offline

Gemma runs without a library by default. If you already have [OpenZIM MCP](https://github.com/cameronrye/openzim-mcp) and local ZIM archives, `--alexandrie` makes just that library available to one client. Litorne does not install a server, download articles or change your other MCP settings.

1. Prepare an absolute path to your own no-argument STDIO launcher outside the project. Its job is to start OpenZIM with access to the intended archives. Restrict its file access and networking separately. The command sandbox does not cover MCP servers.
2. Keep the profile in `~/.config/litorne/mcp.json`. If it already contains a local `alexandrie` entry, check that entry before proceeding. Otherwise use the [example](../examples/alexandrie.json) and replace the placeholder with your launcher path. Do not copy over an existing file.
3. Select only the tools you trust. A lookup needs `zim_search` and reading the article needs `zim_get`. Add `zim_health` for the availability check below. The example lists the eight supported read tools. Each listed tool can run without further approval.

Run the following from the checkout. The first command opens the library in interactive mode. Exit before running the one-shot checks. Use `--connect` in place of `--backend ./examples/fieldfare` to reuse a running server.

```sh
./launch.py --backend ./examples/fieldfare --alexandrie
./launch.py --backend ./examples/fieldfare --alexandrie --json \
  'Use zim_health once. How many archives are readable?'
./launch.py --backend ./examples/fieldfare --alexandrie --json \
  'In the Ékopédia archive, what are two other names for paillage? Read the article and cite the archive and article path.'
```

Check the actual `item.completed` events. Look for an `mcp_tool_call` on `alexandrie`, its tool name, `status: completed` and a matching result. A search snippet alone is insufficient proof of a page read. Check the citation against the `zim_get` result. Your archives and publication dates can differ.

The shortcut uses the account home and rejects an overridden `HOME`, a disabled server, an unsafe profile, a missing executable, HTTP, arguments, credential variables and tools outside the supported list. It ignores other server entries, respects `disabled_tools` and requires the library to start. The profile and both configuration directories must belong to you, without symlinks or group or world write access. Keep the executable outside the project and owned by you or root without group or world write access. Use [the generic MCP option](#connect-mcp-tools) for other configurations.

Use the flag on the client only. Omit it for a session without the library. It is exclusive with `--no-mcp`, `--mcp-config` and the experimental Python repairs. Shell commands remain read-only by default. See [the security boundaries](../SECURITY.md).

## Connect MCP tools

Litorne starts with external MCP servers disabled. It does not import your usual [Codex CLI](https://github.com/openai/codex) servers or credentials.

**What we tested in v0.4.0.** With Codex CLI 0.179.0, the only document server tested end to end was [OpenZIM MCP](https://github.com/cameronrye/openzim-mcp) 3.5.2 in **Alexandrie**, a local offline library. Its STDIO server used [python-libzim](https://github.com/openzim/python-libzim) 3.13.1 and the [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) 2.3.0. The profile exposed eight read-only tools. We checked archive availability with `zim_health`, searched with `zim_search` and passed a result to a separate [arithmetic test server](../tests/mcp_server.py) in the same session.

**What changed in v0.5.0.** Gemma now writes MCP calls in a [shorter format](api.md#mcp-functions). We checked it with the arithmetic server, a small search library and a notebook that writes. On a 32 GB M5 with the rebuilt profile, Alexandrie reported ten readable archives through `zim_health`. A full-text `zim_search` for compost across all ten indexes found Ékopédia's `A/Compost` with zero index failures.

Litorne ships neither Alexandrie nor its archives. For another server, check its authentication requirements and [supported tool schemas](api.md#mcp-functions), then verify a read-only call before enabling more tools.

Start with the [example](../examples/mcp.json). Keep your copy outside the workspace at a path you control. Review the executable, its arguments and every tool before enabling it. An MCP server can act with your account's permissions even in a read-only session.

For a first test, run this from the checkout with a shared engine already running and its client key in the environment. The fixture uses only the Python standard library.

```sh
config="$(mktemp)"
/usr/bin/python3 -I -c '
import json, pathlib
print(json.dumps({"mcp_servers": {"math": {
    "command": "/usr/bin/python3",
    "args": ["-I", str(pathlib.Path("tests/mcp_server.py").resolve())],
    "required": True, "enabled_tools": ["double"]
}}}))' > "$config"
./launch.py --connect --mcp-config "$config" --json 'Use double to double 7.'
```

Look for a completed `mcp_tool_call` for `math` and a result containing `double=14`. In an interactive session, open `/mcp verbose` to check the connected servers and the actual tool list. A model's answer alone cannot establish that a call ran.

Codex CLI 0.179.0 can list its own `codex_tui` server even with `--no-mcp`. This name is reserved. The bridge excludes its thread management functions and tells the model which servers have callable tools. Resource lists alone omit servers that only provide tools.

- Pass `--mcp-config PATH` on each client, including standalone launches. Litorne never imports your global Codex configuration. Use only one of `--mcp-config PATH`, `--alexandrie` and `--no-mcp`. Omitting all three keeps MCP off. None applies to the server.
- Use a UTF-8 JSON object with one `mcp_servers` map (64 KiB, up to 32 servers). Python 3.9 can read it without a TOML package. The launcher validates a subset of [Codex settings](https://developers.openai.com/codex/mcp/) and supplies native CLI overrides to the isolated client, including under `exec --ignore-user-config`. Other settings and duplicate keys are errors.
- For STDIO use an absolute `command`, optional string array `args` and optional `env_vars` such as `["LITORNE_MCP_DOCS_TOKEN"]`. For Streamable HTTP use `url` with HTTPS or loopback HTTP. Omit credentials, query and fragment. For bearer authentication use `"bearer_token_env_var": "LITORNE_MCP_DOCS_TOKEN"`. Supply the value separately in the launching environment. Only explicitly named, nonempty variables with the `LITORNE_MCP_` prefix and uppercase ASCII letters, digits or underscores are forwarded. Never put secrets in arguments, URLs or the file.
- Every enabled server needs a nonempty `enabled_tools` list. Optional `disabled_tools` takes precedence. **Listing a tool grants permission to run it without asking**, even when it can write or send data elsewhere. Use narrowly scoped server credentials and check the [security boundaries](../SECURITY.md). Set `enabled` to false to skip a server.
- Use `required: true` to stop startup on connection failure. Optional servers may be absent from the first request. Set `startup_timeout_sec` and `tool_timeout_sec` to positive whole seconds. The optional `output_token_limit` becomes a Codex per-tool setting for all approved tools on that server. These integers are capped at 32768. The bridge also truncates large results [during replay](api.md#mcp-functions).
- If a tool is missing, check the exact case of its name, the server command, the allowlist and any required environment variables. A connected server can still advertise incompatible schemas. Reduce the list first if a long catalog crowds out conversation history.

## Choose what Codex can change

| Client invocation | Project access |
| --- | --- |
| `./launch.py --backend ./examples/fieldfare` | Read-only |
| `./launch.py --backend ./examples/fieldfare --workspace-write` | Read and write ordinary project files |
| `./launch.py --connect` | Read-only on a running server |
| `./launch.py --connect --workspace-write` | Write access for this client only |

Add a quoted prompt for a single task. The option also works with `--json`. Use the full flag. The launcher rejects it with `--serve`, from the filesystem root and from your home directory. Each client chooses its own permissions. Omit the option for the next client to return to read-only access.

In read-only mode, name a file directly or specify a command and a limit. For example, try `./launch.py --connect --json 'Run only cat README.md and summarize the project in one sentence.'` The launcher no longer requests a preliminary directory listing. The bridge shows a read example and encourages a direct answer. Other requests can still use several tools. These instructions guide Gemma and cannot guarantee an exact command count. Inspect the JSON events if the count matters.

Choose a dedicated project directory and back up your work. Write access permits deletion and overwriting. It does not grant network access to commands. See [Security](../SECURITY.md) for the protected paths and limits.

### Verify the boundaries

Run these checks from the Litorne checkout in a normal macOS terminal with both ports free. The first uses the real Codex CLI and Rust bridge with a simulated model. It checks the resulting files and an independent local network listener. The second uses your installed model to copy a random value between two files in a temporary project.

```sh
/usr/bin/python3 -I tests/permissions.py
/usr/bin/python3 -I tests/codex.py --backend ./examples/fieldfare --workspace-write
```

Omit `--workspace-write` from the second command to require one exact read and a matching answer. A model may reply without calling a tool. Check the command status and the resulting file before relying on an edit.

## Keep logs

```sh
./launch.py --backend ./examples/fieldfare --log logs
```

`bridge.log` holds one JSON line per request: total time, each pass with its prefill and decode counters, the retry type and a fixed error label. The launcher discards engine stderr because it can contain request data. `--log` belongs to the launcher that starts the servers, so `--connect` rejects it. See [what the logs contain](../SECURITY.md#logs).

## Use your own backend

The backend launcher runs with your real `HOME` and normal file and network access until it invokes the sandbox. Review it before use, including any programs it calls. The engine profile covers the server process only.

`--backend` accepts a trusted executable. Litorne calls it with `--serve`, a minimal environment and a fresh `ANE_FIELDFARE_API_KEY`. The executable must replace itself with the engine, apply its own sandbox, bind to `127.0.0.1:18086` and enforce that key on `/v1`. See the [example](../examples/fieldfare) and its [macOS profile](../examples/engine.sb).

The bridge expects `gemma-4-26b-a4b-it` from `GET /v1/models` and streamed Chat Completions with usage and Fieldfare timings. A generic Chat Completions server may omit these fields.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Port unavailable | Quit the previous session. After the HTTP tests, allow macOS time to release the loopback ports. |
| Server exits during startup | Run `./examples/fieldfare --check`. Check the bundle location, converted DFlash file, available memory and macOS sandbox support. |
| Executable hash changed | Verify the new build before intentionally replacing the stored digest. |
| Tool command denied | Use a normal macOS terminal. The native Codex command sandbox cannot be nested inside another Seatbelt profile. |
| Error about timings | Compare the Fieldfare build and response format with the [reference versions](../UPSTREAM.md). |
