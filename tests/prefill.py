"""Exercise the DFlash feature ring on a real, isolated Fieldfare server."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from http.client import HTTPConnection
import json
from pathlib import Path
import secrets
import socket
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import launch


def prompt(count, offset, change_at=None):
    # Token arrays avoid differences in template length or tokenization. Change
    # the first ID between cold requests and keep exactly one shared prefix.
    ids = [1000 + (i * 17 + offset) % 512 for i in range(count)]
    if change_at is not None:
        ids[change_at] += 1024
    return ids


def interrupt(key, count, offset, seconds=None):
    """Leave while the prompt is read, after `seconds`, or once the reply has started."""
    request = {"prompt": prompt(count, offset), "temperature": 0, "max_tokens": 2048, "stream": True}
    connection = HTTPConnection("127.0.0.1", 18086, timeout=300)
    connection.request("POST", "/v1/completions", json.dumps(request),
                       {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    if seconds is None:
        response = connection.getresponse()
        while b'"text"' not in response.readline():
            pass
        response.close()
    else:
        time.sleep(seconds)
    connection.close()


def complete(key, count, offset, cached=0, change_at=None):
    request = {"prompt": prompt(count, offset, change_at), "temperature": 0, "max_tokens": 8, "seed": 42}
    connection = HTTPConnection("127.0.0.1", 18086, timeout=300)
    start = time.perf_counter()
    try:
        connection.request("POST", "/v1/completions", json.dumps(request),
                           {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        response = connection.getresponse()
        data = json.loads(response.read())
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} for {count - cached} new tokens")
    finally:
        connection.close()
    timings = data["timings"]
    generated = data["usage"]["completion_tokens"]
    if (timings["decode_path"] != "speculative" or timings["cache_n"] != cached
            or timings["prompt_n"] != count - cached or data["usage"]["prompt_tokens"] != count
            or not 1 <= generated <= 8 or timings["predicted_n"] != generated
            or data["choices"][0]["finish_reason"] not in ("stop", "length")):
        raise ValueError(f"Unexpected DFlash path or token accounting at {count} tokens")
    return {"tokens": count, "cached": cached, "generated": generated, "prefill_ms": timings["prompt_ms"],
            "seconds": time.perf_counter() - start,
            "sha256": sha256(data["choices"][0]["text"].encode()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--backend", type=Path, required=True)
    args = parser.parse_args()
    with ExitStack() as stack:
        with socket.socket() as check:
            check.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            check.bind(("127.0.0.1", 18086))
        key = secrets.token_hex(32)
        engine = launch.spawn(stack, [args.backend.resolve(strict=True), "--serve"],
                              {**launch.BASE, "HOME": str(Path.home()), launch.ENGINE_KEY: key})
        launch.ready(engine, 18086, key)
        complete(key, 64, 0)
        for size, offset in [(4095, 1), (4096, 2), (4097, 3), (8192, 4)]:
            print(json.dumps(complete(key, size, offset)), flush=True)
        print(json.dumps(complete(key, 8192, 4, cached=8180, change_at=8180)), flush=True)
        warm = complete(key, 8192, 4, cached=7936, change_at=7936)
        print(json.dumps(warm), flush=True)
        complete(key, 64, 0)  # Evict the shared prefix before replaying the same input.
        cold = complete(key, 8192, 4, change_at=7936)
        print(json.dumps(cold), flush=True)
        if (warm["generated"], warm["sha256"]) != (cold["generated"], cold["sha256"]):
            raise ValueError("Reusing the prefix changed the greedy completion")
        # Rewinding more than 4,096 positions must trigger a fresh prefill.
        print(json.dumps(complete(key, 4096, 4, change_at=4080)), flush=True)
        print(json.dumps(complete(key, 32760, 5)), flush=True)
        # A client that leaves must not make the next request read everything again.
        cold = complete(key, 8192, 6)
        complete(key, 64, 0)
        interrupt(key, 8192, 6)
        after_reply = complete(key, 8192, 6, cached=8191)
        interrupt(key, 11000, 6, seconds=0.5)
        after_prefill = complete(key, 8192, 6, cached=8191)
        # More than 4,096 rows wrapped the rings. Nothing before them may be reused.
        interrupt(key, 16000, 6, seconds=3)
        for run in (after_reply, after_prefill, complete(key, 8192, 6)):
            print(json.dumps(run), flush=True)
            if (run["generated"], run["sha256"]) != (cold["generated"], cold["sha256"]):
                raise ValueError("An interrupted request changed the next completion")


if __name__ == "__main__":
    main()
