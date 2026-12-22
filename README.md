<p align="center">
  <img src="assets/litorne.png" width="136" height="136" alt="Litorne, a fieldfare with a chevron on its wing and three connected breast spots">
</p>

<h1 align="center">Litorne v0.4.0</h1>

<p align="center"><strong>Run 4-bit Gemma 4 26B-A4B Instruct locally in Codex CLI on Apple Silicon.</strong></p>

<p align="center">
  <a href="https://github.com/bukowski777/litorne/releases">Published releases</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#enable-thinking-on-demand">Thinking</a> ·
  <a href="#project-edits">Project edits</a> ·
  <a href="optimizations/README.md">M5 optimizations</a> ·
  <a href="SECURITY.md">Security</a> ·
  <a href="README.fr.md" lang="fr">Français</a>
</p>

---

**Ask Codex to find a bug, fix it and run the tests on your Mac.** Litorne connects Codex CLI to [ANE Fieldfare](https://github.com/zw5/ane-fieldfare), which runs Gemma locally. The Rust bridge translates Responses API requests into Chat Completions, streams replies and validates each tool call before handing it back to Codex for execution.

- **Choose when to allow edits.** Sessions start read-only. Enable [`--workspace-write`](#project-edits) to edit the project. Tool commands have no network access in either mode.
- **Gemma writes shell commands directly.** Litorne [converts them to Codex calls](docs/api.md#raw-shell-commands), checks their arguments and blocks command loops that keep returning the same results.
- **Keep the model warm between sessions.** With [`--serve` and `--connect`](#reuse-the-kv-cache), Fieldfare can reuse the start of the context. Each Codex client gets a fresh temporary home.

## Codex performance on Apple M5

**v0.4.0 with optional MCP.** On a 32 GB M5, the [warm code benchmark](docs/benchmark.md#optional-mcp-on-a-32-gb-m5) reached 78.15 tokens/s without MCP, 63.78 with eight tools and 65.25 with nine tools across two servers. [Choose which tools to enable](#use-mcp-tools) for each session.

### Earlier v0.3.0 results

**Nine more tasks solved out of 24 with the same engine.** The [24 GB M5 Pro tests](docs/benchmark.md#v030-task-success) check the files Codex produces after tasks such as fixing a rounding bug, adding tests or editing an SVG.

| One pass per build | Before (`fb62154`) | v0.3.0 before review fixes |
| --- | ---: | ---: |
| Tasks passed | 10/24 | **19/24** |
| Control tasks passed | 1/10 | **6/10** |
| Invalid tool calls across 24 tasks | 22 | **2** |
| Time for 24 tasks | 13 min 35 s | **5 min 36 s** |

**63.01 tok/s median on a 32 GB M5.** After the review fixes, [three read-only turns](docs/benchmark.md#v030-throughput-on-a-32-gb-m5) on AC power reached 50.90, 63.01 and 67.97 tok/s. Timing includes Codex startup, the file read and the answer. The historical tests used a different Fieldfare build. Background load was uncontrolled, so these runs cannot isolate the effect of the bridge on throughput.

## Quick start

To try this experimental setup, install [Codex CLI, Fieldfare and the model files](docs/setup.md#what-you-need) separately. Use stable Rust with 2024 edition support. If you already extracted the v0.4.0 sources, run just the last command inside the extracted folder.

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

## Use MCP tools

**External servers are off by default.** Litorne does not import servers from your [Codex CLI](https://github.com/openai/codex) configuration. The only document server tested end to end with v0.4.0 is [OpenZIM MCP](https://github.com/cameronrye/openzim-mcp) 3.5.2, installed separately for **Alexandrie**. This local library uses [python-libzim](https://github.com/openzim/python-libzim) to read ZIM archives offline.

The Alexandrie test profile allows eight read-only tools. Litorne can use multiple servers in one session. [Configure and test each additional server](docs/setup.md#connect-mcp-tools) before relying on it.

Create your configuration file, then pass `--mcp-config "$HOME/.config/litorne/mcp.json"` to a client or to `--connect`. Check connections with `/mcp verbose`. Each allowed tool can run without confirmation, even outside the command sandbox. Use `--no-mcp` to explicitly disable external servers.

Codex may also display `codex_tui` in `/mcp`, even with `--no-mcp`. This internal server manages conversations. Litorne hides its tools from Gemma.

## Reuse the KV cache

Start a [local server with `--serve`](docs/api.md), then use `--connect` from the same project with the same permissions. Each client gets a fresh empty directory at the same path. This keeps the beginning of the prompt stable so Fieldfare can reuse earlier computations. Concurrent clients get separate paths. Standalone launches start their own engine.

If you already built the [M5 profile](optimizations/README.md) for v0.2.0, you can keep it for normal mode. The initial DFlash shortlist of 32,768 candidates is independent of the context window size.

## Enable Thinking on demand

To use Thinking with Litorne v0.4.0, build the [M5 profile with the Thinking patch](optimizations/README.md), then [link the new server](docs/setup.md#link-your-installation).

From the Litorne checkout, add `--thinking` for an interactive session or a single question.

```sh
./launch.py --backend ./examples/fieldfare --thinking
./launch.py --backend ./examples/fieldfare --thinking 'Compare these two algorithms and explain your choice.'
./launch.py --backend ./examples/fieldfare --thinking-budget 512
```

`--thinking-budget` enables Thinking and limits it to `512`, `1024` or `2048` tokens. With tools enabled, Litorne sets aside 512 of the default 8,192 output tokens for a possible retry. If Gemma uses the entire thinking cap, the first pass has 7,168, 6,656 or 5,632 tokens respectively for text or a tool call. Without tools the first pass has all 8,192 tokens, including Thinking.

Tool confirmations and retries share the request budget. Each new Codex request, including a follow-up after a tool result, starts a new budget. If a write is truncated, Litorne asks Gemma to split it across calls. Capped Thinking requires an engine rebuilt with the experimental [budget patch](optimizations/fieldfare/thinking-budget.patch).

With a [running server](docs/api.md), use `./launch.py --connect --thinking`. Restart the client without the flag to return to normal mode. Permissions stay the same. Gemma may take longer to answer. Private reasoning tokens count toward the output budget and stay hidden.

## Project edits

Sessions start read-only. Quit the session and use `--workspace-write` to let this client create, edit and delete ordinary files in the current project.

The launcher sets `approval_policy="never"` and `skills.include_instructions=false` for this Codex client only. Commands must stay within the selected permissions. The prompt omits the skill catalog. The bridge can retry a [malformed tool call](docs/api.md#malformed-standalone-calls) once within the existing token budget.

```sh
"$litorne/launch.py" --backend "$litorne/examples/fieldfare" --workspace-write
```

Try asking *“Add a test for this function, run it and show me the diff.”* Review the files with `git status` and `git diff`. Omit the flag next time to return to read-only mode. Changes on disk persist.

> [!IMPORTANT]
> Back up your project first. Tool commands have no network access in either mode. The [sandbox](SECURITY.md) blocks common secret paths such as `.env` and `.ssh`, but readable files can still contain secrets. Keep both services on loopback.

Using a shared server? Pass `--connect --workspace-write` to the client that needs edits. See [permissions and tests](docs/setup.md#choose-what-codex-can-change).

## Which model runs on the Mac?

The M5 profile uses [`mlx-community/gemma-4-26b-a4b-it-4bit`](https://huggingface.co/mlx-community/gemma-4-26b-a4b-it-4bit/tree/0d77464eeb233a2da68ebf9d7dc4edaac7db956d) weights converted to `.gturbo`. This is the instruction-tuned version of Gemma 4. Its [mixture-of-experts architecture](https://arxiv.org/pdf/2607.02770) activates about **3.8 billion of its 26 billion parameters per token**.

The [local server](examples/fieldfare) uses Metal, a 32,768-token window shared by input and output, and temperature zero. In the optimized profile, [DFlash](UPSTREAM.md#reference-environment) proposes up to six tokens per step. Gemma verifies them and decides which to keep.

## How does Gemma compare with frontier models?

On the December 2026 [Epoch Capabilities Index](https://epoch.ai/data-insights/naive-eci-frontier), Gemma 4 26B-A4B scores **141.7 points**, behind GPT-6.2 Astra (170.9) and Claude Fable 5.2 (172.4). This index combines multiple evaluations. It cannot predict how often an agent will solve tasks in your repository.

On LiveCodeBench v6 programming problems, [Google reports 77.1%](https://deepmind.google/models/gemma/gemma-4/) for this model with *Thinking* enabled. [Fieldfare disables it by default](https://github.com/zw5/ane-fieldfare/blob/c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82/Sources/ANEFieldfareHotpath/Tokenization/Tokenizer.swift#L258-L286). Neither score measures the 4-bit setup used here. To evaluate a fix, review the diff and run the repository’s tests.

## Historical v0.2.1 results

In normal mode on a 32 GB Mac on AC power, v0.2.1 exceeded 50 tok/s on **7 of 9 read-only turns**. All 18 file reads across both versions succeeded.

| Per-turn metric | v0.2.0 | v0.2.1 |
| --- | ---: | ---: |
| Median throughput, including CLI and tools | 42.74 tok/s | **53.90 tok/s** |
| Turns above 50 tok/s | 1 of 9 | **7 of 9** |
| Median elapsed time | 42.61 s | **32.36 s** |
| Median uncached input tokens | 3,244 | **251** |

Each turn starts a Codex client, reads a file and generates Python code and tests. The [benchmark](tests/benchmark.py#L18-L30) checks the file read and looks for three markers in the reply. It does not execute the generated code. Background load varied and no pair met every load-matching criterion. The measurements do not establish sustained throughput of 50 tok/s.

[Method and detailed results](docs/benchmark.md#v021-experimental) · [M5 measurements in JSON](https://github.com/bukowski777/litorne/releases/download/v0.2.1/litorne-v0.2.1-m5.json) · [Run the benchmark](docs/benchmark.md#run-it)

## API and development

The [local API](docs/api.md) supports text, SSE streaming, JSON replies and one tool call at a time. The reference context is 32,768 tokens. See [Contributing](CONTRIBUTING.md) to test the bridge without model weights.

## Why Litorne?

*Grive litorne* is French for [fieldfare](https://www.oiseaux.net/oiseaux/grive.litorne.html), a nod to the Fieldfare engine. The wing carries a terminal chevron and three connected spots on the breast suggest a neural network.

## License and credits

Litorne is an independent project licensed under [Apache 2.0](LICENSE). Thanks to the teams behind ANE Fieldfare, Turbo Fieldfare, DFlash, Gemma and Codex. See [upstream components and licenses](UPSTREAM.md) and [NOTICE](NOTICE).
