# Credits and provenance

[Litorne](README.md) is a standalone Rust adapter with a Python launcher. It communicates with a separately installed Fieldfare server over HTTP. This repository contains no Swift inference runtime, engine patches, model weights, training corpus, precompiled dependencies or Apple SDK files. References to other projects describe compatibility. Litorne is independent of their maintainers.

## Reference environment

| Component | Source used for testing | License and attribution |
| --- | --- | --- |
| ANE Fieldfare by zw5 | [Base revision c17d0c27](https://github.com/zw5/ane-fieldfare/tree/c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82) | [Apache 2.0](https://github.com/zw5/ane-fieldfare/blob/c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82/LICENSE) and [upstream notices](https://github.com/zw5/ane-fieldfare/blob/c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82/THIRD_PARTY_NOTICES.md) |
| Turbo Fieldfare by drumih and contributors | [Original engine](https://github.com/drumih/turbo-fieldfare) | [Apache 2.0](https://github.com/drumih/turbo-fieldfare/blob/main/LICENSE) |
| Gemma 4 26B-A4B IT by Google DeepMind | [Model card](https://ai.google.dev/gemma/docs/core/model_card_4) and [mlx-community 4-bit checkpoint](https://huggingface.co/mlx-community/gemma-4-26b-a4b-it-4bit/tree/0d77464eeb233a2da68ebf9d7dc4edaac7db956d) | [Gemma license](https://gemma.ai/resources/apache-2/) |
| DFlash by Z Lab | [Checkpoint 77d42027](https://huggingface.co/z-lab/gemma-4-26B-A4B-it-DFlash/tree/77d4202772dfe50b2396ec7bac9cfffc7b9e7057) | Checkpoint under Apache 2.0. The [DFlash code](https://github.com/z-lab/dflash/blob/main/LICENSE) has a separate MIT license. |
| UD French-GSD by Universal Dependencies contributors | [Revision 7110d466](https://github.com/UniversalDependencies/UD_French-GSD/tree/7110d4660ba088b630eb5928a6a1d35523898e05) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| OpenAI Codex CLI | [Project](https://github.com/openai/codex) · [Configuration](https://developers.openai.com/codex/config-reference/) | [Codex license](https://github.com/openai/codex/blob/main/LICENSE) |

The [benchmark](docs/benchmark.md) used a locally tuned Metal engine based on the revision above. The bilingual draft vocabulary uses a ranking derived in part from UD French-GSD, a shortlist of 32,768 candidates and an adaptive limit of six draft tokens per step. The tuned runtime and ranking remain external to the bridge. You can use your own compatible Fieldfare build.

## Distribution

The original Litorne code is available under [Apache 2.0](LICENSE). See [NOTICE](NOTICE). The Rust dependencies in [Cargo.lock](Cargo.lock) have their own licenses. Review their notices before distributing compiled binaries.

This project was developed with AI assistance. The fieldfare logo was generated for Litorne with OpenAI image generation.
