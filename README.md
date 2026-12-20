<p align="center">
  <img src="assets/litorne.png" width="136" height="136" alt="Litorne, a fieldfare with a chevron on its wing and three connected breast spots">
</p>

<h1 align="center">Litorne v0.2.1</h1>

<p align="center"><strong>Run Gemma 4 locally in Codex CLI on Apple Silicon.</strong></p>

<p align="center">
  <a href="https://github.com/bukowski777/litorne/releases/download/v0.2.1/litorne-v0.2.1-source.zip">Download source ZIP</a> ·
  <a href="https://github.com/bukowski777/litorne/releases/tag/v0.2.1">Release notes</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#project-edits">Project edits</a> ·
  <a href="optimizations/README.md">M5 optimizations</a> ·
  <a href="SECURITY.md">Security</a> ·
  <a href="README.fr.md" lang="fr">Français</a>
</p>

---

Litorne connects Codex CLI to [Fieldfare](https://github.com/zw5/ane-fieldfare) on your Mac. The Rust bridge translates Responses API requests into Chat Completions, streams replies and validates tool calls. Codex controls which commands run.

## Codex performance on Apple M5

On a 32 GB Mac on AC power, v0.2.1 exceeded 50 tok/s on **7 of 9 read-only turns**. All 18 file reads across both versions succeeded.

| Per-turn metric | v0.2.0 | v0.2.1 |
| --- | ---: | ---: |
| Median throughput, including CLI and tools | 42.74 tok/s | **53.90 tok/s** |
| Turns above 50 tok/s | 1 of 9 | **7 of 9** |
| Median elapsed time | 42.61 s | **32.36 s** |
| Median uncached input tokens | 3,244 | **251** |

Each turn starts a Codex client, reads a file and generates Python code and tests. Background load varied during generation. No pair met every load-matching criterion. The measurements do not establish sustained throughput of 50 tok/s.

[Method and detailed results](docs/benchmark.md#v021-experimental) · [M5 measurements in JSON](https://github.com/bukowski777/litorne/releases/download/v0.2.1/litorne-v0.2.1-m5.json) · [Run the benchmark](docs/benchmark.md#run-it)

## Reuse the KV cache

Start a [local server with `--serve`](docs/api.md), then use `--connect` from the same project with the same permissions. Each client gets a fresh empty directory at the same path. This keeps the beginning of the prompt stable so Fieldfare can reuse earlier computations. Concurrent clients get separate paths. Standalone launches start their own engine.

The [M5 profile](optimizations/README.md) uses Metal and DFlash with a 32,768-token shortlist and up to six proposed tokens per step. If you already built that engine for v0.2.0, you can keep it.

## Quick start

This experimental setup uses Gemma 4 26B-A4B Instruct in 4 bits, Metal and DFlash. Install [Codex CLI, Fieldfare and the model files](docs/setup.md#what-you-need) separately. Use stable Rust with 2024 edition support. If you downloaded the [v0.2.1 ZIP](https://github.com/bukowski777/litorne/releases/tag/v0.2.1), run just the last command inside the extracted folder. For the main branch, run the full block.

```sh
git clone --branch main https://github.com/bukowski777/litorne.git
cd litorne
cargo build --release --locked
```

Review the backend launcher and [link your engine and checkpoints](docs/setup.md#link-your-installation). Then verify the executable and try a prompt.

```sh
./examples/fieldfare --check
./launch.py --backend ./examples/fieldfare 'What model are you and where do you run?'
```

For a **read-only** session, start from the Litorne checkout.

```sh
litorne="$PWD"
cd /path/to/your/project
"$litorne/launch.py" --backend "$litorne/examples/fieldfare"
```

## Project edits

Sessions start read-only. Quit the session and use `--workspace-write` to let this client create, edit and delete ordinary files in the current project.

```sh
"$litorne/launch.py" --backend "$litorne/examples/fieldfare" --workspace-write
```

Try asking *“Add a test for this function, run it and show me the diff.”* Review the files with `git status` and `git diff`. Omit the flag next time to return to read-only mode. Changes on disk persist.

> [!IMPORTANT]
> Back up your project first. Tool commands have no network access in either mode. The [sandbox](SECURITY.md) blocks common secret paths such as `.env` and `.ssh`, but readable files can still contain secrets. Keep both services on loopback.

Using a shared server? Pass `--connect --workspace-write` to the client that needs edits. See [permissions and tests](docs/setup.md#choose-what-codex-can-change).

## API and development

The [local API](docs/api.md) supports text, SSE streaming, JSON replies and one tool call at a time. The reference context is 32,768 tokens. See [Contributing](CONTRIBUTING.md) to test the bridge without model weights.

## Why Litorne?

*Grive litorne* is French for [fieldfare](https://www.oiseaux.net/oiseaux/grive.litorne.html), a nod to the Fieldfare engine. The wing carries a terminal chevron and three connected spots on the breast suggest a neural network.

## License and credits

Litorne is an independent project licensed under [Apache 2.0](LICENSE). Thanks to the teams behind ANE Fieldfare, Turbo Fieldfare, DFlash, Gemma and Codex. See [upstream components and licenses](UPSTREAM.md) and [NOTICE](NOTICE).
