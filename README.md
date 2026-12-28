<p align="center">
  <img src="assets/litorne.png" width="112" height="112" alt="Litorne, a fieldfare with a chevron on its wing and three connected breast spots">
</p>

<h1 align="center">Litorne</h1>

<p align="center"><strong>Codex CLI, with a model that runs on your Mac.</strong></p>

<p align="center">
  <a href="https://github.com/bukowski777/litorne/releases/tag/v0.6.0">v0.6.0</a> ·
  <a href="#install">Install</a> ·
  <a href="#use">Use</a> ·
  <a href="docs/benchmark.md">Measurements</a> ·
  <a href="SECURITY.md">Security</a> ·
  <a href="README.fr.md" lang="fr">Français</a>
</p>

Ask it to explain a project, fix a bug or write tests. Gemma 4 works locally, with no OpenAI account or key.

<p align="center">
  <img src="assets/session.svg" width="760" alt="A Litorne session on an M5 Pro: Gemma reads two files, fixes one line of price.py, runs the tests, which pass, then explains the change. Total time: 8.8 seconds."><br>
  <sub>Real session, simplified display.</sub>
</p>

## Gemma 4 with an optional offline library

**New in v0.6.0.** Gemma can read a named file directly and consult offline archives with `--alexandrie`. After [installing Litorne](#install), run either command from your project directory.

```sh
litorne-gemma 'Read README.md and explain how to run the tests.'
litorne-gemma --alexandrie 'What other names does Ékopédia give for paillage? Read the article and cite the source.'
```

By default, Gemma runs on your Mac with read-only project access. `--alexandrie` adds your offline library for one client. You need your own ZIM archives, a trusted OpenZIM server and a [personal profile](docs/setup.md#use-alexandrie-offline). The [example](examples/alexandrie.json) lists the eight supported read tools.

Use `--json` to check the sources. A completed `mcp_tool_call` for `zim_search` shows that a search ran. To verify a page read, look for `zim_get` or `zim_get_section` and compare the returned path with the citation. Gemma can make mistakes or rely on snippets alone. Check your archive dates and coverage.

**Can Gemma use the internet?** Litorne disables Codex web search to keep project excerpts out of external queries. Shell commands have no network access, even with `--workspace-write`. Alexandrie reads local snapshots. Check their dates for time-sensitive questions. Other servers you authorize through `--mcp-config` may contact external services with their own permissions. [Security boundaries](SECURITY.md#mcp-permissions).

[M5 results](docs/benchmark.md#gemma-with-optional-alexandrie) · [Python experiments](#testing-v060) · [Limits](#limits)

## Is it for you?

| | |
| --- | --- |
| **You need** | An Apple Silicon Mac with macOS 26 or newer, Xcode, [Homebrew](https://brew.sh) and 20 GB of free disk space. We tested with 24 and 32 GB of memory. |
| **It does well** | Explaining code, fixing a bug, adding a test, editing a file. |
| **It fails more often** | Renaming across a whole project, writing a file of several hundred lines in one go. |

## Install

There are 16 GB to download, then about 2 minutes of compilation on an M5 Pro.

**1. The tools**

```sh
brew install rust
brew install --cask codex
```

**2. The engine and the model.** [Fieldfare](https://github.com/zw5/ane-fieldfare) runs Gemma on the GPU. The last command checks that it answers.

```sh
git clone https://github.com/zw5/ane-fieldfare.git ~/ane-fieldfare
cd ~/ane-fieldfare
git checkout c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82
Scripts/build.sh
.build/swift-hotpath/release/ANEFieldfareInstall --output checkpoints/gturbo/gemma4.gturbo
drafter=checkpoints/dflash/gemma-4-26B-A4B-it-DFlash
curl -fL --create-dirs --output-dir "$drafter" --remote-name-all \
  https://huggingface.co/z-lab/gemma-4-26B-A4B-it-DFlash/resolve/77d4202772dfe50b2396ec7bac9cfffc7b9e7057/{config.json,model.safetensors}
.build/swift-hotpath/release/ANEFieldfareHotpathCLI --backend metal \
  --model checkpoints/gturbo/gemma4.gturbo --chat-prompt 'Say hello.' --temperature 0 --max-new 16
```

If the download stops, run the `ANEFieldfareInstall` command again with `--resume` at the end.

**3. Litorne**

For a new installation, check out the release and build the bridge.

```sh
git clone --branch v0.6.0 --depth 1 https://github.com/bukowski777/litorne.git ~/litorne
cd ~/litorne
cargo build --release --locked
```

**4. Link the two**

```sh
server=~/ane-fieldfare/.build/swift-hotpath/release/ANEFieldfareServer
runtime=~/.local/share/litorne
mkdir -p "$runtime"
ln -s "$server" "$runtime/server"
ln -s ~/ane-fieldfare/checkpoints/gturbo/gemma4.gturbo "$runtime/gemma4.gturbo"
ln -s ~/ane-fieldfare/checkpoints/dflash/gemma-4-26B-A4B-it-DFlash "$runtime/dflash"
shasum -a 256 "$server" | cut -d ' ' -f 1 > "$runtime/server.sha256"
./examples/fieldfare --check
```

**Upgrading from v0.5.2?** Update the launcher and rebuild the bridge for the read-only and Alexandrie changes. For cache restoration, rebuild the [optional M5 profile](optimizations/README.md) and check the new server pin. Reuse the existing model and drafter. Keep the same server running with [`--serve` and `--connect`](docs/api.md).

## Use

If `litorne-gemma` is already installed, use it directly. Otherwise set this alias in your shell for the checkout in `~/litorne`.

```sh
alias litorne-gemma='~/litorne/launch.py --backend ~/litorne/examples/fieldfare'
cd /path/to/your/project
```

| Command | What it does |
| --- | --- |
| `litorne-gemma` | Open a read-only session |
| `litorne-gemma 'Where is the price computed?'` | Ask a single question |
| `litorne-gemma --workspace-write` | Allow edits in this project |
| `litorne-gemma --thinking` | Let Gemma [think before it answers](docs/thinking.md) (M5 profile) |
| `litorne-gemma --alexandrie` | Consult your [local library](docs/setup.md#use-alexandrie-offline) |
| `litorne-gemma --mcp-config ~/.config/litorne/mcp.json` | Add [MCP tools](docs/setup.md#connect-mcp-tools) |

Put your own rules in an `AGENTS.md` file at the root of the project. To keep the model in memory between sessions, use [`--serve` and `--connect`](docs/api.md).

**Tool access.** MCP servers are off by default. Approved tools can run without confirmation. The Alexandrie server must enforce its own file and network restrictions. [Security boundaries](SECURITY.md#mcp-permissions).

## How it works

```mermaid
flowchart LR
  project[(Your project)] <--> codex[Codex CLI]
  codex -- request --> litorne[Litorne]
  litorne -- text --> gemma[Gemma 4 in Fieldfare]
  gemma -- reply --> litorne
  litorne -- checked command --> codex
```

- **Read-only by default.** `--workspace-write` opens the current project only. `.env` and `.ssh` stay blocked.
- **No network for commands.** The engine and the bridge accept connections from your Mac only.
- **Checked commands.** Litorne validates every tool call and stops loops that keep returning the same result.

## Limits

Litorne is experimental. Gemma 4 26B remains [behind frontier models](docs/benchmark.md#how-does-gemma-compare-with-frontier-models) and can overwrite a file it has not read, or change more lines than you asked. Back up your project before you allow edits, review the changes and run your tests. Each session fits in 32,768 tokens.

## Testing v0.6.0

**[Short M5 release check](docs/benchmark.md#v060-release-check).** Eight historical tasks produced eight exact reads and eight usable answers in 1 min 48 s overall. The longest took 17.77 s including tests. With the optional Python checks and experimental F engine, **4 of 8 modules** passed every test and **59 of 64 cases** passed. The five failures affected four modules. We used these tasks during development.

The [throughput benchmark](docs/benchmark.md#v060-release-check) reached a median of **81.64 tokens/s** on the Mac’s usual engine and **77.40** with F. In a separate earlier check, the installed F command fell below the target of 50 at **47.00 tokens/s**. Rates vary with system load and generated output.

With the [F build](optimizations/README.md#explicit-session-reset), the 48 tasks averaged **10 min 39 s instead of 15 min 53 s** on the M5. [Resetting between clients](docs/api.md#experimental-session-reset) retained 182/192 on 24 known tasks and 166/192 on 24 new tasks with identical warm-up. Three new tasks still produced no usable reply. One control timed out at 180 seconds. See the [measurement conditions](docs/benchmark.md#explicit-session-reset-with-gemma). The Python comparison ran without Alexandrie.

We compared C+D2 with C+D2+E on a 32 GB M5 MacBook Pro. Both clients ran the same 24 known Python tasks three times each, alternating which ran first.

**E raised the score from 507 to 546/576 checks, gaining 39 without losing any.** Two tasks account for the entire gain. Voting rose from 0 to 6/8 checks and message moderation from 0 to 7/8 per pass. The eight tasks previously used to validate D2 rose from 47 to 60/64. All nine groups of eight met the thresholds with E, up from six with C+D2. The number of fully correct modules remained at 16/24 per pass.

E locally restores missing dictionary keys in a list of objects or combines per-group counts into one vector. Both clients used the same number of tokens and model calls. Median time including tests went from 10.70 to 10.88 seconds.

**Important limit.** The measured version corrected none of the 42 faulty drafts in three independently written synthetic sets. It left all 42 correct or ambiguous controls unchanged. Improvements on two known tasks do not establish a general benefit on new tasks.

The separate [CSV throughput benchmark](docs/axe-e-m5.md#débit-sur-le-scénario-csv-standard) passed three of four blocks. One generation with the E client hit the 7,680-token limit. The Python checks were inactive for that prompt. All 144 Python trials with a fresh server finished without truncation.

**[Persistent engine on M5](docs/axe-e-m5-persistant.md).** Warming the server once per pass cut total time by 32.5% and lowered the score to 525/576. A separate prototype that resets the DFlash draft vocabulary between tasks cut time by 43.2% and reproduced all 72 reference replies, scoring **182/192 on each of three passes**. Both standard builds omit this diagnostic.

To try it, use the [fixed-cost build](optimizations/README.md#experimental-dflash-scheduling) with [`--json --repair-python --repair-returns`](docs/api.md#experimental-python-return-checks) on a read-only Python 3.9 prompt. Without `--repair-returns`, D2 checks only the declaration. See the [M5 report](docs/axe-e-m5.md) in French, [per-task measurements](docs/axe-e-m5.csv), [benchmark notes](docs/benchmark.md#v060-on-a-32-gb-m5) and earlier comparisons of [C and D2](docs/axe-d-m5.md) and [A/B/C](docs/neon-m5.md).

Read-only remains the default. The launcher no longer requires a directory listing. Multiple reads still work. Codex enforces shell permissions. Use `--workspace-write` to apply changes in the project. Separately enabled MCP servers retain their own permissions.

**Faster follow-up reads in an earlier build.** With the optional [M5 profile](optimizations/README.md), a second lookup after a long file took **2.07 s instead of 2.68 s** in the median. The engine can restore matching system instructions after a long read evicts them. Across three pairs, the full sequence took 16.06 s instead of 17.70 s in the median. The long read itself took 0.10 s more.

The bridge also used **13.6% fewer input tokens** across four recorded Alexandrie searches. Gemma returned the requested article path in all four cases, up from two. We used those examples to tune the formatting.

[Python tickets and M5 measurements](docs/benchmark.md#v060-on-a-32-gb-m5) · [Detailed results in French](docs/experiments.md)

## Learn more

[Detailed setup](docs/setup.md) · [M5 profile](optimizations/README.md) · [Local API](docs/api.md) · [Contributing](CONTRIBUTING.md) · [Credits](UPSTREAM.md)

*Grive litorne* is French for [fieldfare](https://www.oiseaux.net/oiseaux/grive.litorne.html). Independent project under the [Apache 2.0 license](LICENSE).
