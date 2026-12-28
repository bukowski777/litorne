"""Build the optional Metal/DFlash server in a new directory. No model downloads."""

import argparse
from collections import Counter
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import sys

REVISION = "c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82"
LOCK = "df7adc7f3f41e829c6bc4236ca1b232c4e55c8294423aa09948a5d6daef7f3c7"
STOCK = "b9fdb8d234ebb4bbc285fbb4b0717106869b95897c5bbec450634df66c238b8c"
CORPUS = "3071c358be75f8c8c05cc3e676555d2307c2ecca710e4d35174a3d3bcb14d8b2"
TOKENIZER = "cc8d3a0ce36466ccc1278bf987df5f71db1719b9ca6b4118264f45cb627bfe0f"
RANKING = "9e356751a8e9a808a5efa3e9258384b084dfcabf73e55250da53bd9e444a5ea3"
PATCHES = Path(__file__).resolve().parent / "fieldfare"
VOCAB = Path("HotVocabulary/vocab-262144.bin")


def verify(data, expected, label):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"{label} SHA-256 mismatch. Check the pinned version.")
    return data


def checkout(source, output, *, fixed_dflash_costs=False, session_reset=False):
    if session_reset and not fixed_dflash_costs:
        raise ValueError("--session-reset requires --fixed-dflash-costs")
    # Only the named commit is imported. Local edits, hooks and untracked files stay behind.
    source = source.resolve(strict=True)
    output.mkdir(mode=0o700)

    def git(*args):
        # Inherited GIT_DIR and GIT_WORK_TREE would override the fresh destination.
        env = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"}
        subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-C", output, *args],
                       env=env, check=True, stderr=subprocess.PIPE)

    git("init", "-q", "--template=")
    git("-c", "protocol.allow=never", "-c", "protocol.file.allow=always", "fetch",
        "-q", "--depth=1", "--no-tags", "--no-recurse-submodules", source.as_uri(), REVISION)
    git("checkout", "-q", "--detach", REVISION)
    verify((output / "Package.resolved").read_bytes(), LOCK, "Package.resolved")
    git("apply", "--whitespace=error-all", PATCHES / "dflash.patch", PATCHES / "prefill.patch",
        PATCHES / "expert-selection.patch", PATCHES / "thinking.patch",
        PATCHES / "thinking-budget.patch", PATCHES / "interrupted-requests.patch")
    git("apply", "--whitespace=error-all", PATCHES / "system-checkpoint.patch")
    if fixed_dflash_costs:
        git("apply", "--whitespace=error-all", PATCHES / "fixed-dflash-costs.patch")
    if session_reset:
        git("apply", "--whitespace=error-all", PATCHES / "session-reset.patch")


def sentences(data):
    return [line[9:].strip() for line in data.decode("utf-8").splitlines()
            if line.startswith("# text = ")]


def merge(stock, counts):
    # Counter preserves first occurrence when frequencies tie.
    ranked = [token for token, _ in counts.most_common()]
    return list(dict.fromkeys([*stock[:16_384], *ranked, *stock]))[:65_536]


def vocabulary(stock, corpus, tokenizer):
    from tokenizers import Tokenizer

    encoder = Tokenizer.from_str(tokenizer.decode("utf-8"))
    texts = sentences(corpus)
    counts = Counter()
    for start in range(0, len(texts), 512):
        for result in encoder.encode_batch(texts[start:start + 512], add_special_tokens=False):
            counts.update(result.ids)
    # Keep Fieldfare's 16-byte header. The rest is an ordered list of UInt32 IDs.
    ids = merge(struct.unpack("<65536I", stock[16:]), counts)
    data = stock[:16] + struct.pack("<65536I", *ids)
    return verify(data, RANKING, "Generated ranking")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--source", type=Path, required=True, help="Local ANE Fieldfare Git checkout")
    parser.add_argument("--tokenizer", type=Path, required=True, help="Gemma 4 tokenizer.json")
    parser.add_argument("--corpus", type=Path, required=True, help="French-GSD fr_gsd-ud-train.conllu")
    parser.add_argument("--output", type=Path, required=True, help="New directory for source and build")
    parser.add_argument("--fixed-dflash-costs", action="store_true",
                        help="Experiment: keep the M5 cost estimates fixed during speculative decoding")
    parser.add_argument("--session-reset", action="store_true",
                        help="Experiment F: enable explicit session reset with --fixed-dflash-costs")
    args = parser.parse_args()
    if args.session_reset and not args.fixed_dflash_costs:
        parser.error("--session-reset requires --fixed-dflash-costs")
    output = args.output.absolute()
    if output.exists() or output.is_symlink():
        parser.error("--output must be a new directory")
    corpus = verify(args.corpus.read_bytes(), CORPUS, "French-GSD")
    tokenizer = verify(args.tokenizer.read_bytes(), TOKENIZER, "Gemma tokenizer")
    checkout(args.source, output, fixed_dflash_costs=args.fixed_dflash_costs, session_reset=args.session_reset)
    vocab = output / "Sources/ANEFieldfareHotpath" / VOCAB
    stock = verify(vocab.read_bytes(), STOCK, "Fieldfare vocabulary")
    vocab.write_bytes(vocabulary(stock, corpus, tokenizer))
    print(f"Verified bilingual vocabulary {RANKING}", flush=True)

    scratch = output / ".build/swift-hotpath"
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    subprocess.run(["swift", "build", "--scratch-path", scratch, "--force-resolved-versions",
                    "-c", "release", "--product", "ANEFieldfareServer"], check=True, cwd=output, env=env)
    release = scratch / "release"
    bundle = release / "ANEFieldfareHotpath_ANEFieldfareHotpath.bundle/Contents/Resources"
    verify((bundle / VOCAB).read_bytes(), RANKING, "Bundled vocabulary")
    verify((output / "Package.resolved").read_bytes(), LOCK, "Package.resolved")
    print(f"Server ready for review at {release / 'ANEFieldfareServer'}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ImportError, subprocess.CalledProcessError) as error:
        sys.exit(f"Build stopped: {error}")
