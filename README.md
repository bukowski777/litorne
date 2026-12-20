<p align="center">
  <img src="assets/litorne.png" width="136" height="136" alt="Litorne, a fieldfare with a chevron on its wing and three connected breast spots">
</p>

<h1 align="center">Litorne</h1>

<p align="center"><strong>Run Gemma 4 locally in Codex CLI on Apple Silicon.</strong></p>

<p align="center">
  <a href="https://github.com/bukowski777/litorne/releases/tag/v0.2.1">Download v0.2.1</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#project-edits">Project edits</a> ·
  <a href="optimizations/README.md">M5 optimizations</a> ·
  <a href="SECURITY.md">Security</a> ·
  <a href="README.fr.md" lang="fr">Français</a>
</p>

---

Litorne connects Codex CLI to [Fieldfare](https://github.com/zw5/ane-fieldfare) on your Mac. The Rust bridge translates Responses API requests into Chat Completions, streams replies and validates tool calls. Codex controls which commands run.

| Option | How it works |
| --- | --- |
| **Project edits** | Start read-only or add `--workspace-write` to let Codex create, edit and delete ordinary files in the current project for one session. |
| **M5 optimizations** | [Build a separate Fieldfare server](optimizations/README.md). DFlash starts with 32,768 candidates ranked for English and French and proposes up to six tokens per step. The server selects experts to prepare on the GPU without sorting every score. |

The options are independent. The M5 profile leaves model weights and Codex permissions unchanged.

**v0.2.1** stabilizes the prompt prefix for successive `--connect` clients on a [shared server](docs/api.md). In the same workspace and permission mode, Codex gets a fresh empty directory at the same path. This lets Fieldfare reuse more of the KV cache. The v0.2.0 M5 engine remains compatible.

## Quick start

This experimental setup uses Gemma 4 26B-A4B Instruct in 4 bits, Metal and DFlash. Install [Codex CLI, Fieldfare and the model files](docs/setup.md#what-you-need) separately. Use stable Rust with 2024 edition support.

```sh
git clone --branch v0.2.1 https://github.com/bukowski777/litorne.git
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

Quit the read-only session. From the same project directory, enable writes for this client.

```sh
"$litorne/launch.py" --backend "$litorne/examples/fieldfare" --workspace-write
```

Try asking *“Add a test for this function, run it and show me the diff.”* Review the files with `git status` and `git diff`. Omit the flag next time to return to read-only mode. Changes on disk persist.

> [!IMPORTANT]
> Back up your project first. Tool commands have no network access in either mode. The [sandbox](SECURITY.md) blocks common secret paths such as `.env` and `.ssh`, but readable files can still contain secrets. Keep both services on loopback.

Using a shared server? Pass `--connect --workspace-write` to the client that needs edits. See [permissions and tests](docs/setup.md#choose-what-codex-can-change).

## Measure your Mac

On a 32 GB M5 on AC power, [v0.2.1](docs/benchmark.md#v021-experimental) reached a **median of 53.90 tok/s** across nine read-only Codex turns. Seven exceeded 50 tok/s. The v0.2.0 median was 42.74 tok/s across nine turns. Median uncached input fell from 3,244 to 251 tokens. Background load varied and no pair met every comparison criterion.

### Earlier measurements

We tested [v0.1.0](https://github.com/bukowski777/litorne/releases/tag/v0.1.0) on a 32 GB M5 with the optional optimizations. Each median covers three warm turns including CLI startup, a file read and a Python answer.

| Codex session | On AC power | On low battery |
| --- | ---: | ---: |
| Read-only | **50.91 tok/s** | 45.04 tok/s |
| `--workspace-write` | **52.21 tok/s** | Not tested |

Both modes ran the same read task. A separate test verified a file copy on disk. [See all results and run the benchmark](docs/benchmark.md).

## API and development

The [local API](docs/api.md) supports text, SSE streaming, JSON replies and one tool call at a time. The reference context is 32,768 tokens. See [Contributing](CONTRIBUTING.md) to test the bridge without model weights.

## Why Litorne?

*Grive litorne* is French for [fieldfare](https://www.oiseaux.net/oiseaux/grive.litorne.html), a nod to the Fieldfare engine. The wing carries a terminal chevron and three connected spots on the breast suggest a neural network.

## License and credits

Litorne is an independent project licensed under [Apache 2.0](LICENSE). Thanks to the teams behind ANE Fieldfare, Turbo Fieldfare, DFlash, Gemma and Codex. See [upstream components and licenses](UPSTREAM.md) and [NOTICE](NOTICE).
