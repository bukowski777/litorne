# Rebuild the M5 profile

[← Litorne](../README.md) · [Fieldfare setup](../docs/setup.md) · [Measurements](../docs/benchmark.md) · [Credits and licenses](../UPSTREAM.md)

This optional build reproduces the Metal and DFlash settings used for the Litorne benchmark. It creates a separate Fieldfare checkout and server. Your existing engine, weights, Codex settings and permissions stay in place. The normal Litorne launcher never runs this build.

| Change | Effect |
| --- | --- |
| [Bilingual ranking](build.py) | Keep the first 16,384 upstream token IDs. Count tokens in 14,450 French-GSD training sentences, breaking ties by first occurrence. Remove duplicates and fill the remaining slots from the original ranking to reach 65,536 IDs. |
| [DFlash](fieldfare/dflash.patch) | Start with 32,768 candidates. The default block has at most one anchor plus six proposed tokens. The scheduler can shorten it or skip drafting. The target model still verifies proposals. |
| [Expert selection](fieldfare/expert-selection.patch) | Reuse an index buffer and select the top candidates without sorting every score. This affects which experts the GPU prepares in advance, leaving the model’s routing decision intact. Equal scores prefer the lower index. |
| [Thinking](fieldfare/thinking.patch) | Add an authenticated chat route that enables Gemma’s native Thinking template. Filter the private channel by token ID before streaming text and report its token count. The default route keeps the original template. |
| [Thinking budget](fieldfare/thinking-budget.patch) | On an explicitly capped request, close the reasoning channel at its token limit and continue decoding the visible answer. Report the measured count and whether closure was forced. |
| [Chunked prefill](fieldfare/prefill.patch) | Preserve all new DFlash features across layer-major prefill. Submit at most 4,096 rows per Metal update. After confirmed prefix reuse, size temporary buffers for the remaining input. Keep the sliding history needed for a 4,096-token rewind. |
| [Interrupted requests](fieldfare/interrupted-requests.patch) | Keep the prompt in the KV cache when a client leaves during a reply. The next request reads only what follows it. If the client leaves while new input is being read, keep the prefix that was already cached. More than about 4,000 new tokens can overwrite that prefix. The next request may then need to read the whole prompt again. Accept `stop_after_tag`, which ends a reply that starts with `<tool_call>` right after its first `</tool_call>`. Gemma sometimes writes on until the output limit. This option has no effect with Thinking. |
| [System checkpoint](fieldfare/system-checkpoint.patch) | Save the first eligible system turn for both the target and DFlash. Restore only on an exact token match when live reuse cannot cover it. |

The model keeps its 32,768-token context and FP16 KV cache. The four sliding DFlash layers reserve 63.5 MiB more in total on the reference checkpoint. This protects the drafter when the target rewinds beyond 32 tokens. The transient feature buffer takes 33,792 bytes per new token, with a 256-row minimum. Large cold prompts therefore cost more memory than short follow-ups.

## Build in a fresh directory

Use an Apple Silicon Mac with macOS 26 or newer, Git, a Swift 6.2 or newer toolchain and native arm64 CPython 3.9+ with venv and pip. The reference build used Swift 6.4.4. Prepare the [Gemma and DFlash checkpoints](../docs/setup.md#what-you-need) first. Use the existing `tokenizer/tokenizer.json` inside the pinned 4-bit Gemma checkpoint. No weights are downloaded by this recipe.

This build enables the system checkpoint automatically. On the reference model it reserves 240 KiB per token, up to 480 MiB for 2,048 tokens. Larger system turns and already overwritten prefixes are ineligible for capture. See [M5 measurements](../docs/experiments.md).

Review the seven default patches and [build script](build.py) before running them. Run the block from the Litorne checkout in a normal terminal. Set `model` to your converted Gemma directory. Pick a **new** path for `work` and keep it outside your projects.

```sh
model="/absolute/path/to/gemma4.gturbo"
work="$HOME/.local/share/litorne-m5-0.6.0"
(
  set -eu
  umask 077
  test -f "$model/tokenizer/tokenizer.json"
  mkdir -p "$HOME/.local/share"
  mkdir "$work"
  git init -q "$work/fieldfare"
  git -C "$work/fieldfare" fetch --no-tags --depth=1 \
    https://github.com/zw5/ane-fieldfare.git c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82
  curl -q -fsSL --proto '=https' \
    https://raw.githubusercontent.com/UniversalDependencies/UD_French-GSD/7110d4660ba088b630eb5928a6a1d35523898e05/fr_gsd-ud-train.conllu \
    -o "$work/fr_gsd-ud-train.conllu"
  python3 -m venv "$work/venv"
  "$work/venv/bin/python" -I -m pip install --only-binary=:all: --no-deps \
    --require-hashes -r optimizations/requirements.txt
  "$work/venv/bin/python" -I optimizations/build.py \
    --source "$work/fieldfare" --tokenizer "$model/tokenizer/tokenizer.json" \
    --corpus "$work/fr_gsd-ud-train.conllu" --output "$work/optimized"
)
```

An existing local Git checkout containing [the exact commit](https://github.com/zw5/ane-fieldfare/commit/c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82) can replace the two Git commands. Pass its path as `--source`. The builder reads the commit, ignoring working-tree edits. It rejects an existing output directory. If a build stops, inspect its partial output and choose a new directory for the next build.

The [pinned wheel](requirements.txt) supplies the local Hugging Face tokenizer. Hub features are unused. SwiftPM can fetch the dependencies pinned in Fieldfare’s `Package.resolved`. These preparation steps run with your normal account permissions. Review [security boundaries and dependency advisories](../SECURITY.md) before building.

### Experimental DFlash scheduling

The standard build learns its cost estimates from elapsed times. For comparison, build a second server with the optional [fixed-cost patch](fieldfare/fixed-dflash-costs.patch). Use the same inputs as above and a separate output directory.

```sh
"$work/venv/bin/python" -I optimizations/build.py \
  --source "$work/fieldfare" --tokenizer "$model/tokenizer/tokenizer.json" \
  --corpus "$work/fr_gsd-ud-train.conllu" --output "$work/fixed" --fixed-dflash-costs
```

This keeps the initial M5 estimates for draft, verify, plain decoding and throughput. The scheduler still learns from accepted drafts and predicted confidence. The decoder still records elapsed times. This isolates one source of variation without guaranteeing identical outputs. Use `$work/fixed` in place of `$work/optimized` in the verification steps below and give each build its own validation directory.

### Explicit session reset

To try [F on M5](../docs/benchmark.md#explicit-session-reset-with-gemma), reuse the pinned source, model and corpus above. Keep the existing backend intact and choose a new directory. This [patch](fieldfare/session-reset.patch) requires fixed DFlash costs. Both the standard build and the fixed-cost build alone omit it.

```sh
(
  set -eu
  umask 077
  "$work/venv/bin/python" -I optimizations/build.py \
    --source "$work/fieldfare" --tokenizer "$model/tokenizer/tokenizer.json" \
    --corpus "$work/fr_gsd-ud-train.conllu" --output "$work/session" \
    --fixed-dflash-costs --session-reset
  swift test --package-path "$work/session" --scratch-path "$work/session/.build/swift-hotpath" \
    -c release --force-resolved-versions \
    --filter 'HotVocabularyIsolationTests|LMHeadChainInt4Tests|PromptParityTests|ServerIntegrationTests|SpeculationPolicyTests|OpenAIRequestTests'
  cargo build --release --locked
)
```

Keep the bundles beside `$work/session/.build/swift-hotpath/release/ANEFieldfareServer`. Use a separate backend with its own executable checksum, pointing to the same model and drafter. Follow the [verification steps](#verify-and-use) with the new paths. Start the server with `./launch.py --backend /path/to/that/backend --serve` and follow the [reset protocol](../docs/api.md#experimental-session-reset) between clients. The bridge binary takes `--reset-session` as its sole argument. The Python launcher stays unchanged.

### Persistent engine diagnostic

The [M5 persistence study](../docs/axe-e-m5-persistant.md) used the fixed-cost server for all runs except I. In I a [separate patch](fieldfare/diagnostic-draft-reset.patch) resets the draft vocabulary when a request without a system turn follows one with a system turn. This matches the preparation calls in the study. It does not detect general session boundaries or isolate users. Neither build option applies this patch.

To reproduce I, first repeat the fixed-cost build above with a **new** output directory `"$work/isolated"`. From the Litorne checkout, run the following against that disposable source copy. Keep the original server and weights in place.

```sh
(
  set -eu
  copy="$work/isolated"
  patch_file="$PWD/optimizations/fieldfare/diagnostic-draft-reset.patch"
  git -C "$copy" apply --check --whitespace=error-all "$patch_file"
  git -C "$copy" apply --whitespace=error-all "$patch_file"
  swift test --package-path "$copy" --scratch-path "$copy/.build/swift-hotpath" \
    -c release --force-resolved-versions \
    --filter 'HotVocabularyIsolationTests|LMHeadChainInt4Tests|PromptParityTests|SpeculationPolicyTests'
  swift build --package-path "$copy" --scratch-path "$copy/.build/swift-hotpath" \
    -c release --force-resolved-versions --product ANEFieldfareServer
)
```

The test binary is `$work/isolated/.build/swift-hotpath/release/ANEFieldfareServer`. Use a separate local backend with its own checksum and bundles. Follow [the preparation sequence for I](../docs/axe-e-m5-persistant.md#reproduire-les-appels-de-préparation) before comparing fresh clients.

## Verify and use

The builder checks SHA-256 for the corpus, tokenizer, upstream vocabulary, dependency lock, generated vocabulary and packaged copy. The expected **ranking** digest is `9e356751a8e9a808a5efa3e9258384b084dfcabf73e55250da53bd9e444a5ea3`. Server binaries can differ between machines. Review your build and pin your own executable.

Run the optional Swift tests with full Xcode selected. They use a separate build directory. The draft history test needs the DFlash checkpoint under `$work/optimized/checkpoints/dflash/gemma-4-26B-A4B-it-DFlash` (a symlink works). Check the test report for skips.

```sh
ANE_FIELDFARE_TEST_CHECKPOINT="$model" swift test --package-path "$work/optimized" --scratch-path "$work/validation" \
  -c release --force-resolved-versions --filter 'litorneRestoresTargetAndDraft|litorneReservedRowsLimitRewindWithoutMovingTheCursor|litorneReplyEndsAfterItsFirstCallOnly|OpenAIRequestTests|litorneSizesScratchAfterCheckingReuse|litorneDraftRetainsSlidingWindowAfterRewind|VerifyExpertSelectionTests|SpeculationPolicyTests|ServerIntegrationTests|PromptParityTests'
```

In [Link your installation](../docs/setup.md#link-your-installation), keep the original model and drafter paths. Replace just the `server` assignment before running the setup block.

```sh
server="$work/optimized/.build/swift-hotpath/release/ANEFieldfareServer"
```

Keep the Swift bundles next to the executable. For `--thinking`, use this build with the matching development bridge. Earlier engines still work in normal mode. Verify with `./examples/fieldfare --check`, then [measure both client profiles](../docs/benchmark.md). The runtime remains read-only by default. Throughput depends on workload, available GPU time and power conditions.

With the server stopped, run `/usr/bin/python3 -I tests/codex.py --backend ./examples/fieldfare --thinking` from the Litorne checkout. This checks that Codex reads a temporary file, returns its exact contents and reports a positive count of hidden tokens.

Run `/usr/bin/python3 -I tests/prefill.py --backend ./examples/fieldfare` separately. The test starts its own local server, checks DFlash and prefix counts across chunk boundaries, exercises 32,760 input tokens with room for eight generated tokens, and leaves requests midway to check what the next one reuses. It prints timing and output digests and then stops the server.

The Swift patches adapt ANE Fieldfare under [Apache 2.0](../LICENSE). The generated ranking incorporates [UD French-GSD](https://github.com/UniversalDependencies/UD_French-GSD/tree/7110d4660ba088b630eb5928a6a1d35523898e05) by Universal Dependencies contributors. Preserve attribution and [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) when sharing the derived ranking. The corpus and ranking are generated or obtained locally.
