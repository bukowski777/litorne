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

The launcher reads the Apple chip name for the temporary model catalog. If it cannot identify the chip, the catalog says *Apple Silicon*. The model family, quantization and use of DFlash come from the reference profile. Edit [gemma4.json](../gemma4.json) if your setup differs. Restart Codex to reload the profile.

## Choose what Codex can change

| Client invocation | Project access |
| --- | --- |
| `./launch.py --backend ./examples/fieldfare` | Read-only |
| `./launch.py --backend ./examples/fieldfare --workspace-write` | Read and write ordinary project files |
| `./launch.py --connect` | Read-only on a running server |
| `./launch.py --connect --workspace-write` | Write access for this client only |

Add a quoted prompt for a single task. The option also works with `--json`. Use the full flag. The launcher rejects it with `--serve`, from the filesystem root and from your home directory. A server never stores the permission choice. Omit the option for the next client to return to read-only access.

Choose a dedicated project directory and back up your work. Write access permits deletion and overwriting. It does not grant network access to commands. See [Security](../SECURITY.md) for the protected paths and limits.

### Verify the boundaries

Run these checks from the Litorne checkout in a normal macOS terminal with both ports free. The first uses the real Codex CLI and Rust bridge with a simulated model. It checks the resulting files and an independent local network listener. The second uses your installed model to copy a random value between two files in a temporary project.

```sh
/usr/bin/python3 -I tests/permissions.py
/usr/bin/python3 -I tests/codex.py --backend ./examples/fieldfare --workspace-write
```

Omit `--workspace-write` from the second command to test a real read-only turn. A model may reply without calling a tool. Check the command status and the resulting file before relying on an edit.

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
