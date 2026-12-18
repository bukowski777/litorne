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

To measure the write-enabled profile, replace the last command inside the subshell with `/usr/bin/python3 -I tests/benchmark.py --workspace-write`. Both profiles use the same task and leave the input file unchanged. To test a real write separately, stop the shared server and run `/usr/bin/python3 -I tests/codex.py --backend ./examples/fieldfare --workspace-write`. It verifies a copy of a random value on disk in a temporary project.

One arithmetic request warms the server. Three fresh Codex clients each read a file through `exec_command` and generate a Python module and tests from the same French prompt. The benchmark verifies one successful file read, a completed turn and the presence of `def `, `unittest` and `Decimal`. It never runs generated code. These checks do not establish that the generated program is correct.

The metric divides the output tokens reported by Codex by wall time, including client startup, prompt processing, tool call, file read and final response. Model startup and warm-up are excluded. The program writes JSON and exits unsuccessfully if the median is below 50 tokens/s or a required interaction fails.

## v0.1.0 on Apple M5

On 18 December 2026 we built the [optional Fieldfare profile](../optimizations/README.md) from the pinned sources. The 65,536 token IDs and all 21 runtime resource files matched the locally tuned installation byte for byte. The executable was built locally with Swift 6.4.4. The loaded weights were unchanged.

The test Mac had an Apple M5, 32 GB of unified memory, macOS 27.3 and Codex CLI 0.178.0. We used Gemma 4 26B-A4B IT in 4 bits, Metal, DFlash, temperature zero and a 32,768-token context. To leave an existing session running, only the loopback ports were changed in the test copy, from 18086/18087 to 18096/18097. The workload and threshold are unchanged.

| Power and permissions | Turn 1 | Turn 2 | Turn 3 | Median tokens/s | Server startup |
| --- | ---: | ---: | ---: | ---: | ---: |
| Low battery, read-only | 61.99 | 45.04 | 31.22 | 45.04 | 3.61 s |
| AC power, read-only | 50.91 | 53.35 | 50.05 | **50.91** | 3.54 s |
| AC power, `--workspace-write` | 60.48 | 52.21 | 51.81 | **52.21** | 3.87 s |

The first series missed the target as the battery dropped from 6% to 3%. After connecting a 100 W charger, both profiles passed. Power, GPU load and output lengths varied. These observations cannot isolate the effect of any single change or establish a minimum speed. The write-enabled series still asked for a read only. A separate cold Codex turn copied a random value into a file and verified it on disk in 11.82 seconds.

## Earlier permission comparison · 18 December 2026

Apple M5 with 32 GB unified memory, macOS 27.3, Metal, Gemma 4 26B-A4B IT in 4 bits, Codex CLI 0.178.0, temperature zero, 32,768-token context. The Mac ran on battery with Edge open. We used ports 18096 and 18097 to keep another local session intact.

| Client profile | Turn 1 | Turn 2 | Turn 3 | Median tokens/s | Server startup |
| --- | ---: | ---: | ---: | ---: | ---: |
| [a7de8f7](https://github.com/bukowski777/litorne/commit/a7de8f7e18491cfe7e41dab28818cc771cf6f1f5), read-only | 46.10 | 48.73 | 45.57 | 46.10 | 4.23 s |
| [82c4ed4](https://github.com/bukowski777/litorne/commit/82c4ed404c89cb5175fe75f2733b3bf5d1d865f3), read-only | 51.50 | 51.13 | 49.22 | **51.13** | 3.64 s |
| `82c4ed4`, `--workspace-write` | 51.08 | 50.65 | 51.18 | **51.08** | 3.55 s |

Both profiles at `82c4ed4` met the median target on this workload. One read-only turn fell below 50 tokens/s. Three turns per profile cannot establish a minimum speed, a speedup from the change or the time needed to edit a particular project.

## Earlier AC power run · 18 December 2026

The following measurements cover the initial commit (`a7de8f7`) on the same Mac with Edge closed and the second session idle.

| Warm turn | Output tokens | Wall time | Tokens/s |
| --- | ---: | ---: | ---: |
| 1 | 1,539 | 26.99 s | 57.03 |
| 2 | 1,632 | 24.52 s | 66.55 |
| 3 | 1,551 | 24.28 s | 63.89 |

The median was **63.89 tokens/s** across three warm turns. Starting the server took another 3.87 seconds. The other Fieldfare process used 0.01 seconds of CPU time during this series.

The external Fieldfare build used local changes to the draft vocabulary and expert selection, with up to six draft tokens per step. The [v0.1.0 build recipe](../optimizations/README.md) now reproduces these changes. Weights remain separate. A stock engine can produce different timings and text.

### How much did the earlier results vary?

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
