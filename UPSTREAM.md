# Credits and provenance

[Litorne](README.md) is a standalone Rust adapter with a Python launcher. It communicates with a separately installed Fieldfare server over HTTP. The optional build recipe applies seven Swift patches by default and offers two additional patches for experiments. The full engine, weights, training corpus, generated ranking, compiled dependencies and Apple SDK files remain external. Litorne is independent of the upstream maintainers.

## Reference environment

| Component | Source used for testing | License and attribution |
| --- | --- | --- |
| ANE Fieldfare by zw5 | [Base revision c17d0c27](https://github.com/zw5/ane-fieldfare/tree/c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82) | [Apache 2.0](https://github.com/zw5/ane-fieldfare/blob/c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82/LICENSE) and [upstream notices](https://github.com/zw5/ane-fieldfare/blob/c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82/THIRD_PARTY_NOTICES.md) |
| Turbo Fieldfare by drumih and contributors | [Original engine](https://github.com/drumih/turbo-fieldfare) | [Apache 2.0](https://github.com/drumih/turbo-fieldfare/blob/main/LICENSE) |
| Gemma 4 26B-A4B IT by Google DeepMind | [Model card](https://ai.google.dev/gemma/docs/core/model_card_4) and [mlx-community 4-bit checkpoint](https://huggingface.co/mlx-community/gemma-4-26b-a4b-it-4bit/tree/0d77464eeb233a2da68ebf9d7dc4edaac7db956d) | [Gemma license](https://gemma.ai/resources/apache-2/) |
| DFlash by Z Lab | [Checkpoint 77d42027](https://huggingface.co/z-lab/gemma-4-26B-A4B-it-DFlash/tree/77d4202772dfe50b2396ec7bac9cfffc7b9e7057) | Checkpoint under Apache 2.0. The [DFlash code](https://github.com/z-lab/dflash/blob/main/LICENSE) has a separate MIT license. |
| UD French-GSD by Universal Dependencies contributors | [Revision 7110d466](https://github.com/UniversalDependencies/UD_French-GSD/tree/7110d4660ba088b630eb5928a6a1d35523898e05) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Hugging Face Tokenizers | [0.22.2](https://pypi.org/project/tokenizers/0.22.2/) for preparing the optional ranking | [Apache 2.0](https://github.com/huggingface/tokenizers/blob/v0.22.2/LICENSE) |
| OpenAI Codex CLI | [Project](https://github.com/openai/codex) · [Configuration](https://developers.openai.com/codex/config-reference/) | [Codex license](https://github.com/openai/codex/blob/main/LICENSE) |

## Optional engine changes

The experimental flag `--fixed-dflash-costs` adds a separate [scheduling change and tests](optimizations/fieldfare/fixed-dflash-costs.patch) to the same pinned revision under the same license. The default build skips this patch.

The [draft vocabulary diagnostic and its Metal test](optimizations/fieldfare/diagnostic-draft-reset.patch) use that same revision and license. The build script never applies this research patch.

The optional [F patch and tests](optimizations/fieldfare/session-reset.patch) target the same Fieldfare revision under Apache 2.0. F reuses the vocabulary restoration code and Metal test from the diagnostic. An authenticated request under the engine's generation gate explicitly resets both token lists, the prefix, the system checkpoint and the decoder positions. Build F with both [experimental flags](optimizations/README.md#explicit-session-reset).

The [M5 recipe](optimizations/README.md) applies [DFlash settings](optimizations/fieldfare/dflash.patch), [partial expert selection](optimizations/fieldfare/expert-selection.patch), [chunked prefill](optimizations/fieldfare/prefill.patch), [optional Gemma Thinking](optimizations/fieldfare/thinking.patch), [its budget](optimizations/fieldfare/thinking-budget.patch), [a cache that survives interrupted requests](optimizations/fieldfare/interrupted-requests.patch) and [a system KV checkpoint](optimizations/fieldfare/system-checkpoint.patch) to the pinned ANE Fieldfare revision. The patches mark the Litorne changes. They retain the upstream Apache 2.0 terms and [third-party notices](optimizations/fieldfare/THIRD_PARTY_NOTICES.md).

The generator tokenizes the training sentences in UD French-GSD, ranks the IDs by frequency and merges them into the Fieldfare vocabulary. The derived ranking is under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Keep the source credit, license link and description of the transformation with any redistributed ranking. See the [benchmark](docs/benchmark.md) for the conditions of the measurements.

## Design references for capped Thinking

The implementation was written for Litorne and Fieldfare. It adds no runtime dependency. The budget design follows the separation between a forced closing marker and room for an answer in [mlx-swift-lm](https://github.com/ml-explore/mlx-swift-lm/blob/0566fdf778ca83ef14a2f0f7a8d7444da4891163/Libraries/MLXLMCommon/ThinkingBudget.swift#L98-L151). [mlxcel](https://github.com/lablup/mlxcel/blob/2b2fd3f902e974992c9d543c3c8187ff91ba83a1/src/server/thinking_budget.rs#L555-L601) illustrates overriding the sampled token before committing it. [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/de66854b32405bd7a174e32a4b7f6782cc960ed9/common/parsers/gemma4.cpp#L313-L355) documents native Gemma tool boundaries. Litorne retains its separate validated text protocol for Codex tools.

The shell guard draws on [ForgeCode's comparison of tool names and arguments](https://github.com/tailcallhq/forgecode/blob/a22b49288856d5b3f3ca57e8532683d54a662c8c/crates/forge_app/src/hooks/doom_loop.rs#L52-L103). Litorne additionally requires identical results and limits the check to consecutive shell calls in the current user turn.

## Distribution

The original Litorne code is available under [Apache 2.0](LICENSE). See [NOTICE](NOTICE). The Rust dependencies in [Cargo.lock](Cargo.lock) have their own licenses. Review their notices before distributing compiled binaries.

This project was developed with AI assistance. The fieldfare logo was generated for Litorne with OpenAI image generation.
