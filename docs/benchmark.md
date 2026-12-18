# Measure a full Codex turn

[← Litorne](../README.md) · [Test program](../tests/benchmark.py) · [Workload](../tests/workload.txt)

## Run it

Build the release binary and [prepare Fieldfare](setup.md). From a normal macOS terminal in the checkout, run the following block with both local ports free. The first call starts the shared engine. A temporary client key stays inside the subshell.

```sh
(
  set -eu
  export LITORNE_API_KEY="$(/usr/bin/openssl rand -hex 32)"
  ./launch.py --backend ./examples/fieldfare --serve &
  server=$!
  trap 'kill -TERM "$server" 2>/dev/null || true; wait "$server" 2>/dev/null || true' EXIT
  until printf 'Authorization: Bearer %s\n' "$LITORNE_API_KEY" |
    curl --noproxy '*' -fs --max-time 2 -H @- http://127.0.0.1:18087/health >/dev/null
  do
    kill -0 "$server" 2>/dev/null || exit 1
    sleep 1
  done
  /usr/bin/python3 -I tests/benchmark.py
)
```

One arithmetic request warms the server. Three fresh Codex clients each read a file through `exec_command` and generate a Python module and tests from the same French prompt. The benchmark verifies one successful file read, a completed turn and the presence of `def `, `unittest` and `Decimal`. It never runs generated code. These checks do not establish that the generated program is correct.

The metric divides the output tokens reported by Codex by wall time, including client startup, prompt processing, tool call, file read and final response. Model startup and warm-up are excluded. The program writes JSON and exits unsuccessfully if the median is below 50 tokens/s or a required interaction fails.

## Reference run · 18 December 2026

Apple M5 with 32 GB unified memory, macOS 27.3, Metal, Gemma 4 26B-A4B IT in 4 bits, Codex CLI 0.178.0, Litorne 0.1.0, temperature zero, 32,768-token context. The Mac was on AC power. The test used ports 18096 and 18097 to keep a second session intact. Only the port numbers differed from the published launcher and bridge.

| Warm turn | Output tokens | Wall time | Tokens/s |
| --- | ---: | ---: | ---: |
| 1 | 1,539 | 26.99 s | 57.03 |
| 2 | 1,632 | 24.52 s | 66.55 |
| 3 | 1,551 | 24.28 s | 63.89 |

The median was **63.89 tokens/s** across three warm turns. Starting the server took another 3.87 seconds. The other Fieldfare process used 0.01 seconds of CPU time during this series.

The external Fieldfare build used local changes to the draft vocabulary and expert selection, with up to six draft tokens per step. Those changes and weights are not included in Litorne. A stock engine can produce different timings and text.

## How much did the results vary?

Each row uses three warm turns of the same task. The last three rows use the same release code.

| Version and conditions | Median tokens/s |
| --- | ---: |
| Local prototype, original instructions | 39.90 |
| Local prototype, updated model description | 40.30 |
| First Litorne build, Teams hidden | 52.64 |
| Intermediate tool confirmation build | 40.91 |
| Release, Edge and Teams hidden | 46.00 |
| Release, Edge closed, another Fieldfare session starting during the test | 36.26 |
| Release, Edge closed, other Fieldfare session idle | 63.89 |

Across all nine release turns the median was **49.88 tokens/s**. Background load and generated text varied between runs. These results cannot isolate the effect of a single change or guarantee a minimum throughput. Short replies are particularly sensitive to startup and prompt costs.
