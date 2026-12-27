<p align="center">
  <img src="assets/litorne.png" width="112" height="112" alt="Litorne, a fieldfare with a chevron on its wing and three connected breast spots">
</p>

<h1 align="center">Litorne</h1>

<p align="center"><strong>Codex CLI, with a model that runs on your Mac.</strong></p>

<p align="center">
  <a href="https://github.com/bukowski777/litorne/releases">v0.5.2</a> ·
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

## Testing v0.6.0

**Experimental review branch.** [v0.5.2](https://github.com/bukowski777/litorne/releases/tag/v0.5.2) remains the latest release. Start with the [open problem and reproduction steps](docs/experiments.md#point-de-reprise) in French or the [M5 measurements](docs/benchmark.md#v060-on-a-32-gb-m5) in English.

**Ask for one read and get one read.** On a 32 GB M5, Codex ran exactly the requested command on **8/8 Python tickets**, up from **0/8** with v0.5.2. Each turn took less than 90 seconds including checks. Server startup and warm-up are excluded.

**Seven usable answers out of eight.** Gemma repeated itself while writing the SSE parser. Litorne reported a failed turn after 85.77 s. Five modules passed every test. **53 of 64 planned cases passed**, with 56 executed. JSON merge and CSV invoices still have errors. These eight examples also helped us tune the instructions. Results can vary on another run.

Read-only remains the default. The launcher no longer requires a directory listing. Multiple reads still work. Codex enforces shell permissions. Use `--workspace-write` to apply changes in the project. Separately enabled MCP servers retain their own permissions.

**Faster follow-up reads in an earlier build.** With the optional [M5 profile](optimizations/README.md), a second lookup after a long file took **2.07 s instead of 2.68 s** in the median. The engine can restore matching system instructions after a long read evicts them. Across three pairs, the full sequence took 16.06 s instead of 17.70 s in the median. The long read itself took 0.10 s more.

The bridge also used **13.6% fewer input tokens** across four recorded Alexandrie searches. Gemma returned the requested article path in all four cases, up from two. We used those examples to tune the formatting.

[Python tickets and M5 measurements](docs/benchmark.md#v060-on-a-32-gb-m5) · [Detailed results in French](docs/experiments.md)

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

```sh
git clone https://github.com/bukowski777/litorne.git ~/litorne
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

```sh
alias litorne='~/litorne/launch.py --backend ~/litorne/examples/fieldfare'
cd /path/to/your/project
```

| Command | What it does |
| --- | --- |
| `litorne` | Open a read-only session |
| `litorne 'Where is the price computed?'` | Ask a single question |
| `litorne --workspace-write` | Allow edits in this project |
| `litorne --thinking` | Let Gemma [think before it answers](docs/thinking.md) (M5 profile) |
| `litorne --mcp-config ~/.config/litorne/mcp.json` | Add [MCP tools](docs/setup.md#connect-mcp-tools) |

Put your own rules in an `AGENTS.md` file at the root of the project. To keep the model in memory between sessions, use [`--serve` and `--connect`](docs/api.md).

**MCP**: external servers are off by default. We tested [OpenZIM](https://github.com/cameronrye/openzim-mcp) end to end with the Alexandrie library. Each tool you allow runs without confirmation, even outside the sandbox.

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

## Learn more

[Detailed setup](docs/setup.md) · [M5 profile](optimizations/README.md) · [Local API](docs/api.md) · [Contributing](CONTRIBUTING.md) · [Credits](UPSTREAM.md)

*Grive litorne* is French for [fieldfare](https://www.oiseaux.net/oiseaux/grive.litorne.html). Independent project under the [Apache 2.0 license](LICENSE).
