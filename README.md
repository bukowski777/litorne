<p align="center">
  <img src="assets/litorne.png" width="136" height="136" alt="Litorne, a fieldfare with a chevron on its wing and three connected breast spots">
</p>

<h1 align="center">Litorne</h1>

<p align="center"><strong>A lightweight bridge for local AI on Mac.</strong><br>
Run Gemma 4 in Codex CLI. Read a project or opt into local edits.</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="docs/setup.md">Fieldfare setup</a> ·
  <a href="optimizations/README.md">M5 profile</a> ·
  <a href="docs/api.md">API</a> ·
  <a href="SECURITY.md">Security</a> ·
  <a href="CONTRIBUTING.md">Contribute</a> ·
  <a href="README.fr.md" lang="fr">Français</a>
</p>

---

[Fieldfare](https://github.com/zw5/ane-fieldfare) runs Gemma on Apple Silicon. Codex CLI speaks the Responses API. Litorne translates between the two on your Mac, including streamed text and tool requests. The Rust bridge validates tool calls. Codex decides which commands can run and returns the results.

```text
Codex CLI  ── /v1/responses ──▶  Litorne  ── /v1/chat/completions ──▶  Fieldfare
                                 :18087                               :18086
```

**Experimental · macOS · Apple Silicon**

The reference setup uses Gemma 4 26B-A4B Instruct in 4 bits, Metal and DFlash. The server, weights and Codex CLI are separate installations. Use a compatible Fieldfare build or [rebuild the optional M5 profile](optimizations/README.md) with a French–English token ranking, up to six draft tokens and partial expert selection.

## Quick start

### 1. Build the bridge

Use a current stable Rust toolchain with the 2024 edition. The project was tested with Rust 1.93.0, Python 3.9 and Codex CLI 0.178.0. The first Cargo build downloads the locked dependencies.

```sh
git clone https://github.com/bukowski777/litorne.git
cd litorne
cargo build --release --locked
cargo test --release --locked
/usr/bin/python3 -I tests/profile.py
/usr/bin/python3 -I tests/backend.py
```

**Try the protocol without a model.** With both ports free, run `/usr/bin/python3 -I tests/protocol.py`. It starts a mock Fieldfare endpoint and exercises the real Rust bridge, including streaming, authentication and rejected tool calls.

### 2. Connect Fieldfare

Follow the [one-time setup](docs/setup.md) to link your own trusted Fieldfare build and converted checkpoints. Review the backend launcher before running it. It verifies the pinned executable, then starts the server inside the macOS sandbox.

```sh
./examples/fieldfare --check
./launch.py --backend ./examples/fieldfare 'What model are you and where do you run?'
```

### 3. Work in a project

Start Codex from a directory you are comfortable letting the model read. The launcher creates a temporary Codex profile and two short-lived service keys. Quitting the client stops the services it started.

```sh
litorne="$PWD"
cd /path/to/your/project
"$litorne/launch.py" --backend "$litorne/examples/fieldfare"
```

The default session is **read-only**. Try asking *“Read README.md and tell me how to run the tests.”*

### 4. Allow edits for one session

Quit the previous session and run this command from the project directory.

```sh
"$litorne/launch.py" --backend "$litorne/examples/fieldfare" --workspace-write
```

Codex can now create, edit and delete ordinary files in that directory and its subdirectories. Start with a clean working tree or a disposable copy. Review the diff before committing. Tool networking stays off. Omit the flag next time to return to read-only access. See [permissions and verification](docs/setup.md#choose-what-codex-can-change).

> [!IMPORTANT]
> Read-only access can still expose confidential files. Start with a clean project directory. Keep both services bound to loopback. Review the [sandbox boundaries](SECURITY.md) before using your own data.

## What works

| Capability | Scope |
| --- | --- |
| Responses | Streaming SSE or a single JSON response, text input and output |
| Tool calls | One declared function or custom tool per turn, with results carried in the next request |
| Codex CLI | Interactive sessions, one-shot prompts and JSONL output. Read-only by default, project edits by opt-in |
| Local inference | One generation at a time, 32,768-token reference context, temperature zero |

Image input, hosted tools, parallel tool calls, live web search and stored conversations are outside the current scope. See the [request contract](docs/api.md) for supported fields, errors and examples.

## Measure your Mac

[Run the benchmark](docs/benchmark.md) to measure a warm conversation that reads a file and writes a Python answer. It counts CLI startup and tool time. Short replies, GPU load and prompt content can change throughput substantially.

On a 32 GB M5 connected to power, the [v0.1.0 test](docs/benchmark.md#v010-on-apple-m5) reached a median **50.91 tokens/s** in read-only mode and **52.21 tokens/s** with workspace edits enabled. An earlier low-battery run measured 45.04 tokens/s. Each series used three warm turns.

## Why Litorne?

*Grive litorne* is French for [fieldfare](https://www.oiseaux.net/oiseaux/grive.litorne.html), a nod to the Fieldfare engine. The wing carries a terminal chevron and three connected spots on the breast suggest a neural network.

## License and credits

Litorne is an independent project licensed under [Apache 2.0](LICENSE). Thanks to the teams behind ANE Fieldfare, Turbo Fieldfare, DFlash, Gemma and Codex. See [upstream components and licenses](UPSTREAM.md) and [NOTICE](NOTICE).
