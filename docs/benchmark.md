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

To compare one or more MCP servers, pass `--mcp-config /absolute/path/to/mcp.json` to the benchmark. Use the same engine, workload, permissions and warm-up for each configuration. Collect the three rates and their median, input, cached and output tokens. Startup and discovery are part of each client turn. A new catalog can invalidate the cached prefix. Keep the 50 tokens/s threshold for this code task. Measure actual MCP calls separately because server and result processing times vary.

To measure the write-enabled profile, replace the last command inside the subshell with `/usr/bin/python3 -I tests/benchmark.py --workspace-write`. Both profiles use the same task and leave the input file unchanged. To test a real write separately, stop the shared server and run `/usr/bin/python3 -I tests/codex.py --backend ./examples/fieldfare --workspace-write`. It verifies a copy of a random value on disk in a temporary project.

One arithmetic request warms the server. Three fresh Codex clients each read a file through `exec_command` and generate a Python module and tests from the same French prompt. The benchmark verifies one successful file read, a completed turn and the presence of `def `, `unittest` and `Decimal`. It never runs generated code. These checks do not establish that the generated program is correct.

The metric divides the output tokens reported by Codex by wall time, including client startup, prompt processing, tool call, file read and final response. Model startup and warm-up are excluded. The program writes JSON and exits unsuccessfully if the median is below 50 tokens/s or a required interaction fails.

## v0.6.0 on a 32 GB M5

### v0.6.0 release check

The short check runs the historical eight tasks once, keeps all 64 cases and reuses the permission, startup and library evidence for the same build. The separate standard throughput test still requires three clients and a median of at least 50 tokens/s. Repeat the longer [48-task comparison](axe-f-m5.md) when evaluating a new engine or measuring transfer to new tasks.

On 28 December 2026, the installed launcher used Gemma 4 26B-A4B IT 4-bit, Codex CLI 0.180.0 and the optional F server on AC power. Each task had a new read-only client with `--connect --json --repair-python --repair-returns`, one confirmed reset and the same neutral warm-up. No MCP server or Thinking was enabled. We sealed each reply and stopped the server before running the private tests under the macOS sandbox. One attempt per task, in the order shown. Total wall time including startup, preparation and grading was 108.48 s.

| Historical task | Cases passed | Client and tests |
| --- | ---: | ---: |
| H1 · JSON merge | 7/8 | 6.68 s |
| H2 · Cent allocation | 8/8 | 13.71 s |
| H3 · SSE parser | 6/8 | 10.30 s |
| H4 · Dependencies | 8/8 | 10.04 s |
| H5 · CSV invoices | 7/8 | 15.17 s |
| H6 · SemVer | 8/8 | 17.77 s |
| H7 · API quota | 8/8 | 8.09 s |
| H8 · Calendar slots | 7/8 | 14.86 s |

All eight clients ran exactly one `cat ticket.txt`, saw the right file and returned one usable Python block in under 90 s including tests. Four modules passed all cases. The total was **59/64** against a minimum of 53, with five incorrect results. Median time was 12.01 s and p75 was 14.94 s. All eight final answer digests matched the first F pass in the [full study](axe-f-m5.csv). These are development tasks. The private cases and generated solutions are excluded from the repository.

The table below keeps four separate runs on the same M5. Each used the same CSV question and the checks from `tests/benchmark.py`, an arithmetic warm-up and three new clients. No Python repair ran. The installed command used the optional F build. The library profile exposed its eight tools, with **no library call** on this code task.

| Entry point and engine | Individual rates in tokens/s | Median | Target ≥ 50 |
| --- | --- | ---: | --- |
| Installed command · F | 45.25, 47.00, 50.34 | 47.00 | Missed |
| Installed command · F with Alexandrie | 36.33, 51.93, 68.60 | 51.93 | Met |
| Repository benchmark · existing pinned Fieldfare | 74.97, 85.75, 81.64 | 81.64 | Met |
| Repository benchmark · F | 73.88, 77.40, 81.45 | 77.40 | Met |

After the first miss we ran the unmodified repository program against both servers with request timings enabled. The pre-existing server checksum starts with `465fb41c222e`, F with `cd1ef09d001b`. The two entries used the same model and drafter weights. All twelve interactions completed. The later results do not cancel the first miss. The runs used different temporary folders and generated different outputs. The Mac's other workloads were uncontrolled. These numbers cannot isolate the cost of the launcher, prove a speedup from enabling Alexandrie or guarantee a minimum throughput.

### Gemma with optional Alexandrie

The [client shortcut](setup.md#use-alexandrie-offline) selects a single local library. We tested the Gemma 4 26B-A4B IT 4-bit model with Fieldfare, the experimental F engine, Codex CLI 0.180.0 and OpenZIM MCP 3.5.2 on a 32 GB M5. This setup had ten readable archives. The [example profile](../examples/alexandrie.json) lists the eight read tools.

On 28 December 2026, the initial prompt made three search attempts on one question. It also answered an article question with the correct terms and citation from a snippet without opening the page. We adjusted the instructions for `--alexandrie` and repeated the same two checks with a fresh engine session per question. In the revised battery-powered pilot, one cross-archive search returned the exact requested path `A/Compost` with no failed indexes. For the other question the client searched, fetched `A/Paillage` from the March 2021 Ékopédia archive, and cited both the archive and path with the correct two terms. Each check used one question that had already informed the instructions. These checks establish feasibility only.

The installed one-shot command also started and stopped its own engine. On battery, the article question took 80.98 s including startup and shutdown. It made one search and three `zim_get` calls, returned both terms and cited the archive filename and article path. This single check is separate from the shared-server comparison.

The first attempt at an 18-client comparison switched to battery at client 10. We retained its ten observations separately and excluded the entire interrupted series from timing aggregates. Five of five shortcut clients and three of five generic clients passed the functional checks. Both generic clients asked to read the article failed to open it. This incomplete run cannot establish a speed difference.

Separately, a deterministic backend drove the installed bridge, real Codex client and local library through a health check, search and article read. The tool catalog contained the eight selected names, then none on the next client without the flag. The Mac's library launcher uses its own sandbox. With synthetic files its profile allowed reading inside the library and denied reading outside it, writing a file and connecting to a loopback listener. Other installations must enforce their own restrictions.

The [permissions test](../tests/permissions.py) reached a loopback listener from the test harness, then attempted the same connection from a Codex shell command. The command failed and the listener received no request in both read-only and workspace-write modes. This test covers the command sandbox. An independently configured MCP server may have its own network access.

### Explicit session reset with Gemma

On the [F build](../optimizations/README.md#explicit-session-reset), [288 Python trials](axe-f-m5.md) on AC power compared restarting C+D2+E on each task with a reset before each new client. Both modes sent the same neutral request before the client. Across three passes, each mode scored 182/192 on the 24 known tasks and 166/192 on the 24 new ones per pass. The 48 tasks averaged 15 min 53 s with restarts and 10 min 39 s with explicit resets. The reduction reached 36.5% on known tasks and 30.4% on new ones. A control on the last pass timed out at 180 seconds. The first two passes on new tasks saved 26.2% combined. Three new tasks consistently failed to produce a usable answer. The engine comparison did not enable Alexandrie. A separate comparison without warm-up was interrupted and is excluded.

### Keeping C+D2+E loaded, 28 December 2026

We ran the same 24 known Python tasks in three orders with a new client per task. The [paired measurements](axe-e-m5-persistant.csv) include server startup, preparation, client time and tests. The baseline restarted the server for each task and scored 182/192 on all three passes.

Keeping the server running and warming it once per pass cut total time by 32.5%. Scores fell to 170, 178 and 177 out of 192. Two replies were unusable, including one generation that reached the 7,680-token limit. A fresh-server control run reproduced all 24 reference replies on the second order.

In a separate experiment, we sent a short system request once per server and a neutral request before each task. The [diagnostic build](../optimizations/README.md#persistent-engine-diagnostic) also restored the initial DFlash draft vocabulary at the transition to the neutral request. This cut total time by 43.2% against the historical baseline. The second pass took 38.0% less time than the fresh-server control. All 72 answers matched the reference byte for byte. The [report](axe-e-m5-persistant.md) includes [block timings](axe-e-m5-persistant-blocs.csv), a swap interruption and the limits of this protocol. The diagnostic is specific to these requests and offers no general session isolation.

### Return checks after D2, 28 December 2026

The [optional E check](api.md#experimental-python-return-checks) runs after D2. Both clients used the same fixed-cost DFlash engine (C), prompt, bridge, temperature and one read-only file command. We restarted the server and sent the same neutral warm-up before each client. Every pair used the same task and reversed order on the next pass. The control client was rerun for every pair. All 24 tasks were known when E was designed.

| Tasks | Checks with C+D2 | Checks with E | Complete modules in each arm | Groups meeting thresholds, C+D2 → with E |
| --- | ---: | ---: | ---: | ---: |
| Historical | 177/192 | 177/192 | 12/24 | 3/3 → 3/3 |
| Second set | 189/192 | 189/192 | 21/24 | 3/3 → 3/3 |
| D2 validation set | 141/192 | 180/192 | 15/24 | 0/3 → 3/3 |
| All three passes | 507/576 | 546/576 | 48/72 | 6/9 → 9/9 |

Within each group of eight tasks, all eight reads must be exact and each answer usable in under 90 seconds, with at least four complete modules and 53 of 64 checks passing. E affected only voting and message counts in the last group. Both modules still have failing cases. Each pair had identical text after D2 and before E. The two clients used the same number of input tokens, output tokens and model calls in each pair.

All 72 answers per client were usable and within the time budget. Median time including tests was 10.70 s for C+D2 and 10.88 s with E, with p75 values of 13.24 and 13.05 s. The median of paired differences was −0.04 s. The local E check took 0.56 ms at p75 and 3.16 ms at most. There is no clear evidence of a speedup.

The [CSV](axe-e-m5.csv) has 144 AC-powered trials. An [interrupted trial](axe-e-m5-incident.csv) switched to battery and was retained separately. We restarted its pair on AC in the same order. The rerun gave the same answer and all eight case results.

The [standard throughput check](axe-e-m5-debit.csv) uses the unchanged CSV prompt above, so the Python 3.9 checks are inactive. Three of four blocks passed. The first generation after the file read in block three, using the E client, hit the 7,680-token limit. The client failed and the block has no median. The [fixed-directory control](axe-e-m5-debit-fixe.csv) is a separate comparison. We kept the original failure in the reported results.

None of 42 faulty synthetic drafts was repaired from its original description. A further 42 correct or ambiguous controls remained unchanged. The [report](axe-e-m5.md) separates these [synthetic examples](axe-e-m5-extraits.csv) and a [diagnostic with explicit contracts](axe-e-m5-format.csv) from the M5 results. Treat E as an experiment for specific forms of output.

### Python declaration repair, 28 December 2026

We repeated each of the 16 tasks from the [Neon comparison](neon-m5.md) three times against a fresh C control. The first client (D1) asked Gemma for a single corrected declaration. It fixed the annotation but rejected the proposed rename on all three runs. The second (D2) copies an explicit name locally and asks Gemma only about an evaluated union annotation. The [optional flag](api.md#experimental-python-declaration-repair) is off by default. Both runs used the same fixed-cost DFlash engine, without the A hint or Thinking.

| Campaign | Client | Checks | Complete modules | Usable under 90 s | Median / p75 | Longest | Sets meeting all criteria |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [D1](axe-d1-m5.csv) | C | 321/384 | 30/48 | 42/48 | 13.06 / 15.98 s | 35.02 s | 0/6 |
| D1 | C+D1 | 345/384 | 33/48 | 45/48 | 13.63 / 17.08 s | 38.86 s | 3/6 |
| [D2](axe-d-m5.csv) | C | 321/384 | 30/48 | 42/48 | 12.37 / 14.68 s | 21.54 s | 0/6 |
| D2 | C+D2 | 366/384 | 33/48 | 48/48 | 12.63 / 14.42 s | 21.52 s | 6/6 |

A set of eight requires eight exact reads, eight usable answers each strictly under 90 seconds, four complete modules and at least 53/64 passing cases. A usable answer can be wrong. Timing includes the full client turn and Python checks, with failures retained. Each trial starts a fresh server and uses a neutral warm-up before the timer. The client never sees the tests. Each campaign alternates which client runs first and reverses the order in the next pass. The second campaign starts each pair in the opposite order from the first.

All 48 D2 drafts matched their C controls byte for byte. Six final answers changed by one line each. The version task gained 24 cases and pagination gained 21. No other case changed. Median paired latency increased by 15 ms. The 45 checks without a model call took 2.71 ms at p75 inside the repair function. The three calls added 51 output tokens. The [throughput control](axe-d-m5-debit.csv) exceeded 50 tokens/s in all four blocks. It used the shared launcher with repair inactive on a prompt without a Python minor version.

The original 16 tasks were known when we designed D. On [eight additional tasks](axe-d-m5-validation.csv) written independently after D2 was frozen, both clients scored 47/64 on each pass (141/192 total). All 24 answers per client were usable and 15 modules were correct. Neither client met the 53-case threshold. None of the 24 D2 turns needed a declaration edit. The [full report](axe-d-m5.md) also covers 12 independent declaration checks, including a failed joint repair, and the limitations of quoted annotations under Python 3.9.

The second pass on that separate set had a power interruption at trial 24. We kept both original observations and repeated that pair once on AC in the same order. The [power log](axe-d-m5-incident.csv) distinguishes both pairs. Scores and answers matched exactly. The 48 AC observations had median times of 9.91 s for C and 10.17 s for C+D2. All 192 trials on the original 16 tasks used AC power throughout.

### Neon comparison, 28 December 2026

We ran the full set of eight combinations of a Python compatibility hint, a 512-token Thinking budget and fixed DFlash scheduling costs. Each configuration received the same 16 tasks three times. Eight tasks had been used for development and eight were held out. The [full report](neon-m5.md) and [384 measurements](neon-m5.csv) separate the two sets.

With the reference launcher, the fixed-cost build returned identical text on all three runs of each task. Fourteen tasks yielded three usable answers. The build passed 153/192 historical cases and 168/192 new cases. The reference passed 153 and 160 respectively. The eight extra passes came from one task. Across all four pairs of configurations with and without fixed costs, the overall number of passing cases was unchanged. No configuration met all eight-task release criteria in any run.

We ran the unchanged throughput test in two opposite orders, with a launcher adapter to select the client and pass the Thinking budget. C reached 97.98 tokens/s against 84.12 for Neon in the first block, then 96.71 against 98.20 in the reverse block. Swap usage rose by 1,303.5 MiB during the first reference block. These results do not establish a speedup. The hint is inactive on this workload because the request specifies no Python minor version.

Fifteen of the sixteen blocks passed. The reverse-order block for Thinking alone failed when the third turn hit the output limit. The benchmark reported no median for that block. The [throughput CSV](neon-m5-debit.csv) records the failed block with turn 0 and blank rates. It also reports rates excluding reasoning tokens while preserving the original elapsed times.

### Earlier builds, 27 December 2026

On 27 December 2026 we tested Gemma 4 26B-A4B IT 4-bit on AC power with Metal, DFlash, macOS 27.3 and Codex CLI 0.180.0. All runs used a 32,768-token context and temperature zero. [Full results in French](experiments.md) include the failed combined-file pilot and the reproduction procedure.

### Review build 2b8f300f with launcher 5783720c

The identifiers are local SHA-256 prefixes for the release-mode bridge and the launcher. Each of the 16 complete development runs used the requested command exactly once on all eight tasks. The current build returned **seven usable answers, five fully correct modules and 53 passes out of 64 planned cases**. The JSON merge passed 7/8 and CSV invoices passed 6/8. The SSE parser produced no module, so only 56 cases ran. Median time including checks was 7.42 s, p75 was 9.21 s and the maximum was 85.77 s. The last figure includes a failed turn.

After the successful read, Gemma kept repeating text while generating Python. The bridge reported a failed turn. The [review notes](experiments.md#point-de-reprise) list the code paths and the model-free regression test. The throughput benchmark has yet to run on this exact combination. Release remains on hold.

### Intermediate read-only build ee87be67

The original v0.5.2 client and the first v0.6.0 preview both ran extra commands on all eight Python tickets. The new read-only launcher and bridge allow a direct file read. The shell sandbox, the model and the output limits are unchanged. The same eight examples helped us refine the instructions. This is a development set. The intermediate build ran separately on the same machine, in the same order as the initial comparison.

Each ticket requires exactly one `cat ticket.txt`, the correct file contents and one completed answer containing a single Python block. Eight hidden tests check each module in separate macOS sandbox processes. An answer must be callable and finish in **under 90 s including tests**. At least four modules must pass every test and at least 53 of the 64 cases must pass. Server startup and a neutral warm-up are excluded. There are no edits, retries or manual choices between code blocks within a run.

**This earlier build met the ticket thresholds but failed the separate throughput workload’s interaction checks.** Eight commands matched, all eight modules ran and all 64 cases executed. Four modules passed all eight tests. The overall score was **53/64**. Including checks, the median was 8.27 s, the p75 was 9.92 s and the maximum was 11.42 s. Client time alone was 7.85 s at the median and 9.43 s at the p75.

| Module | Passed | Including tests |
| --- | ---: | ---: |
| JSON merge | 7/8 | 4.60 s |
| Cent allocation | 8/8 | 7.20 s |
| SSE parser | 1/8 | 8.78 s |
| Dependencies | 8/8 | 7.77 s |
| CSV invoices | 6/8 | 10.98 s |
| SemVer | 7/8 | 11.42 s |
| API quota | 8/8 | 6.06 s |
| Calendar slots | 8/8 | 9.57 s |

The largest remaining error source was splitting and interpreting SSE input. The other failures involved nested JSON creation, duplicate and quoted invoice data, and numeric version handling. The read-only fix controls how Litorne presents tools and results. It cannot guarantee correct generated code.

### Three paired project sessions with the intermediate build

Each version used its own launcher and bridge with the same two input files. We alternated version order. All 18 answers were correct. The second lookup followed a read of over 5,700 new tokens, enough to exceed the live cache’s rewind limit.

| Workload | v0.5.2 median / p75 | v0.6.0 median / p75 |
| --- | ---: | ---: |
| First request | 2.45 / 2.84 s | 2.01 / 2.02 s |
| Long read | 11.87 / 12.08 s | 11.97 / 12.13 s |
| Second lookup | 2.68 / 2.90 s | 2.07 / 2.11 s |
| Full three-client sequence | 17.70 / 17.78 s | 16.06 / 16.25 s |

The optional profile restored 452–454 system tokens on the second lookup. The baseline reused none. Median lookup time fell by 22.9% and median total time by 9.3%. The long read itself took an extra 0.10 s in the median. Two sequences were faster overall and one was 0.055 s slower. The launcher and the bridge also changed. These runs cannot isolate the effect of the checkpoint or establish how often it will help. The checkpoint occupies up to 480 MiB on the reference model.

### Alexandrie and throughput

Four recorded Alexandrie searches used 34,963 new tokens instead of 40,480. Exact article paths rose from two to four. These replays used the same inputs as during development and did not invoke the read-only launcher.

Before the read-only change, the standard code workload on v0.5.2 measured 52.13, 46.58 and 43.08 tokens/s (median 46.58). The v0.6.0 preview measured 53.89, 56.70 and 50.93 tokens/s (median 53.89). The generated answers varied.

### Python tickets before the read-only fix

We first compared v0.5.2 with the v0.6.0 preview in normal mode, alternating which version ran first. Each ticket had one attempt per version with a new server, a neutral warm-up and a read-only Codex client. The timer covered the whole client turn, including failures, and excluded server startup, warm-up and scoring. Python 3.9.6 ran eight hidden cases per ticket in isolated macOS processes without network access or writes.

**Neither version met the strict protocol on any ticket.** All 16 attempts issued more than the one permitted command. The target was 90 s including checks, with a 180 s generation timeout. The table separately scores the final module without the command-count condition. We made no edits or manual block selections. Missing or unusable answers earn zero.

| Ticket | v0.5.2 | v0.6.0 preview |
| --- | ---: | ---: |
| JSON merge | 3/8 · 13.7 s | 3/8 · 11.2 s |
| Cent allocation | 8/8 · 28.7 s | timeout · 180.1 s |
| SSE parser | not testable · 121.3 s | timeout · 180.1 s |
| Dependencies | 8/8 · 26.1 s | 8/8 · 20.7 s |
| CSV invoices | 7/8 · 30.2 s | 8/8 · 29.5 s |
| SemVer | timeout · 180.1 s | 0/8 · 29.1 s |
| API quota | not testable · 27.9 s | not testable · 29.2 s |
| Calendar slots | not testable · 35.7 s | not testable · 29.1 s |

Both versions returned four testable modules and solved two tickets in full when ignoring the extra commands. v0.5.2 passed 26 of 64 planned checks and the preview passed 19. Each executed 32 checks. The median client turn was 29.46 vs 29.17 s, the p75 was 57.09 vs 67.12 s, and total time was 463.72 vs 509.00 s. The preview timed out twice compared with once for v0.5.2. One sample per task cannot establish causality.

On a separate reverse-order repeat of the cent allocation ticket, both versions read the file and issued several unsuccessful commands. Neither returned a correct solution. We retained the first attempts for scoring.

A separate Responses API control sent the eight tasks directly without tools, with a 4,096-token output cap and the same hidden tests. v0.5.2 solved 4/8 (52/64 cases) and v0.6.0 solved 4/8 (53/64 cases). The completed answers matched byte for byte in 4/8 pairs. This measures a different workflow. The local ticket suite is separate from the repository’s project-editing tests.

## v0.5.0: same tasks, less rereading

On 22 and 23 December 2026 we ran v0.4.0 (`9401592`) and v0.5.0 on the same 24 GB M5 Pro, on AC power, with Codex CLI 0.179.0 and the [task test](#v030-task-success). Each version made two passes over the 24 tasks and the ten control tasks. A task passes when its files are right and the turn ends without an error. v0.5.0 used the rebuilt [M5 profile](../optimizations/README.md).

| Two passes | v0.4.0 | v0.5.0 |
| --- | ---: | ---: |
| Tasks passed, of 48 | 35 | **43** |
| Control tasks passed, of 20 | 16 | **20** |
| Median time per task | 6.6 s | **3.4 s** |
| Average time for the 24 tasks | 439 s | **209 s** |
| Prompt tokens read for the 24 tasks, average | 104,317 | **57,252** |
| Tokens written for the 24 tasks, average | 32,953 | **13,732** |

The model and its speed are the same. The time went into reading or writing text that nobody used:

| What Gemma no longer does | v0.4.0 | v0.5.0 |
| --- | ---: | ---: |
| Read the instructions again when a session starts (median) | 1,626 tokens, 1.46 s | **72 tokens, 0.16 s** |
| Read a long session again after an interrupted reply | 13,610 tokens, 13.4 s | **40 tokens, 0.2 s** |
| Read it again before Codex summarizes it | 13,475 tokens, 13.3 s | **49 tokens, 0.2 s** |
| Write on after its first tool call, for the 24 tasks | 134 s | **0 s** |

The first and third gains come from the bridge. The other two need the rebuilt engine.

Each v0.4.0 task had 150 s, as in v0.3.0, and two of them were stopped at that limit. The longest v0.5.0 task took 80 s. Two passes are a small sample: one or two tasks change from one pass to the next. v0.5.0 was faster on 23 of the 24 tasks. Both versions failed twice to rename a function across a project and to write a long module.

The last two fixes came from three of the control tasks: a file replaced without being read, and a loop that ended without an answer. These tasks are therefore no longer an independent control. Before the fixes, earlier builds of v0.5.0 had passed 49 of 60 over six passes, about the same rate as v0.4.0.

The final build also corrects three details found in review. They change no decision on the 989 file writes recorded during our tests. One more pass with this build gave 22 of 24 tasks in 234 s and 10 of 10 control tasks. One failure was still open: after a correct answer, Gemma repeated the same command until the output limit. The bridge now [stops such a reply](api.md#repeated-text).

Nineteen more requests use one file of 37 to 83 KB, too long for a single reply: count lines in a log, change one function, replace a README with a short one. In one pass, v0.4.0 passed 2 of 19 and v0.5.0 passed 15. We stopped v0.4.0 after 150 s per request, or 600 s for the first six. No v0.5.0 request took more than 106 s. Ten of them helped us choose how v0.5.0 handles long files, so this is not a control.

We also asked short questions about two small projects in the default read-only mode, in English and in French. The first set helped us choose the new instructions. The second one is a control. The table shows the final build of v0.5.0. An earlier build with the same instructions gave 15 and 12 right answers. In one of its answers, v0.4.0 announced a change that the sandbox had refused.

| One pass | v0.4.0 | v0.5.0 |
| --- | ---: | ---: |
| Right answers, first set of 16 | 8 | **15** |
| Right answers, control set of 12 | 5 | **11** |
| Answers in the language of the question, of 28 | 17 | **27** |
| Average time per question | 6.7 s | **1.8 s** |

## v0.5.0 throughput on a 32 GB M5

On 23 December 2026, we ran the [full-turn benchmark](#run-it) with the v0.5.0 source release (`68b440c`) on a 32 GB Apple M5 on AC power. The Mac ran macOS 27.3, Codex CLI 0.179.0, Rust 1.100.1, system Python 3.9.6 and the rebuilt [M5 profile](../optimizations/README.md) with 4-bit Gemma and DFlash. Both series used the read-only profile with Thinking off.

We ran the Alexandrie series first, with eight read-only tools enabled, then the series without MCP. Each series started a fresh engine, ran one arithmetic warm-up and timed three fresh clients. The timed task reads a file through `exec_command` and generates Python code. The Alexandrie runs include tool discovery in the measured time and the tool catalog in the prompt.

| Configuration | Run | Wall time (s) | Input tokens | Cached input tokens | Output tokens | Tokens/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Alexandrie enabled | 1 | 24.25 | 13,809 | 13,610 | 1,756 | 72.40 |
| Alexandrie enabled | 2 | 21.47 | 13,809 | 13,656 | 1,615 | 75.24 |
| Alexandrie enabled | 3 | 22.17 | 13,809 | 13,656 | 1,678 | 75.67 |
| Without MCP | 1 | 17.84 | 1,172 | 972 | 1,484 | 83.18 |
| Without MCP | 2 | 17.04 | 1,171 | 1,018 | 1,472 | 86.40 |
| Without MCP | 3 | 16.25 | 1,169 | 1,018 | 1,435 | 88.33 |

Median end-to-end throughput was **75.24 tokens/s with Alexandrie enabled** and **86.40 tokens/s without MCP**. All six turns passed the file-read and response checks and exceeded the 50 tokens/s target. Background load was uncontrolled.

## v0.5.1 Alexandrie latency on a 32 GB M5

On 23 December 2026, we compared v0.5.0 with the compact Alexandrie prompts included in v0.5.1. Both variants used Codex CLI 0.179.0, the same rebuilt Fieldfare M5 profile and eight read-only OpenZIM tools on a 32 GB M5 on AC power. Each scenario used three fresh engines and clients per variant, with the same prompt and archive set. The search trials alternated between variants.

| Scenario | Median turn, v0.5.0 | Median turn, compact profile | Median new input tokens, v0.5.0 / compact profile |
| --- | ---: | ---: | ---: |
| `zim_health` server status | 21.61 s | **7.41 s** | 9,695 / 3,005 |
| `zim_search` full-text search for compost | 30.17 s | **19.48 s** | 12,735 / 8,093 |

From client launch through the final response, including engine startup, the medians went from 25.74 s to 11.70 s for health and from 34.65 s to 23.64 s for search. Every health turn reported ten readable archives. Every search covered ten indexes with zero failures and found Ékopédia's `A/Compost`. Median search tool time was 1.53 s before and 1.54 s after. The search results remain complete in the model prompt. [Per-trial data](https://github.com/bukowski777/litorne/releases/download/v0.5.1/litorne-v0.5.1-m5.json)

## Optional MCP on a 32 GB M5

On 22 December 2026 we ran the same warm file-read and code task with Codex CLI 0.179.0, Rust 1.100.1, system Python 3.9.6 and the existing 4-bit Gemma and DFlash engine on macOS 27.3. A local timer captured Codex events through stdout closure, using the benchmark workload and success checks. Each row has its own arithmetic warm-up and three fresh read-only clients. The three candidate rows shared a running engine.

| Configuration | Three turns (tokens/s) | Median | Median input / cached tokens |
| --- | --- | ---: | ---: |
| v0.3.0 without MCP | 75.56, 78.91, 77.34 | 77.34 | 3,992 / 3,758 |
| v0.4.0 candidate without MCP | 78.83, 77.02, 78.15 | 78.15 | 4,048 / 3,812 |
| One server, eight tools | 60.05, 63.78, 68.05 | 63.78 | 16,663 / 16,427 |
| Two servers, nine tools | 64.61, 73.55, 65.25 | 65.25 | 16,760 / 16,526 |

The MCP tools were available but the task only called the shell. The larger catalog increased the context even with a warm cache. Client startup through the turn-start event took a median 0.25 s without MCP and 0.81 s with both servers. Output length and background load varied. Three samples cannot establish a speedup from adding a second server. The candidate measurements preceded final fixes to numeric equality and disabled tool handling, the exclusion of internal thread tools and a short list of callable servers added to the prompt.

## v0.3.0: task success

[`tests/tasks.py`](../tests/tasks.py) gives a real Codex client 24 small edits in temporary projects: fix a bug, add a test, edit an SVG with `<mask>`, write a long file. It scores each one by running the result. Since v0.5.0 the turn must also end without an error. With a server started as above, run `/usr/bin/python3 -I tests/tasks.py --timeout 150` from the same subshell.

On 22 December 2026 we ran it on a 24 GB M5 Pro with Codex CLI 0.179.0 and the unchanged M5 engine. Ten more tasks, never used to choose a setting, served as a control.

| Per pass | `fb62154` | v0.3.0 candidate (before review fixes) |
| --- | ---: | ---: |
| Tasks passed, of 24 | 10 | **19** |
| Control tasks passed, of 10 | 1 | **6** |
| Invalid calls, 24 tasks | 22 | **2** |
| Elapsed time, 24 tasks | 815 s | **336 s** |

Each column is a single pass. The previous build, which differs only in its retry wording and idle limit, passed 16 and 18 tasks, then 7 and 7 control tasks. A checker error had rejected one correct script in the first of those passes and is now fixed. Expect a difference of one or two tasks between passes. The gain comes from fewer rejected calls and loops, not from faster generation.

Thinking capped at 512 tokens passed 19 tasks on that previous build, took 634 s, and the engine rejected three replies with a malformed thinking channel. It stays off by default. A cold prompt of 32,760 tokens took 44.5 s to ingest.

On AC power, `tests/benchmark.py` measured a median of 120.5 tok/s in the read-only profile and 122.5 tok/s with `--workspace-write`. The baseline measured 132.7 tok/s read-only earlier that day, under a different load.

## v0.3.0 throughput on a 32 GB M5

On 22 December 2026 we ran the [read-only benchmark](#run-it) on an Apple M5 with 32 GB of memory, AC power, macOS 27.3 and Codex CLI 0.179.0. We used the release build of `6a562a9` (Rust 1.100.1) after the review fixes and the installed Fieldfare executable (SHA-256 prefix `e1d3c44e`). Thinking was off. One shared server handled the warm-up and all three timed clients.

| Turn | Output tokens | Uncached input tokens | Wall time | End-to-end tok/s |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1,603 | 232 | 31.49 s | 50.90 |
| 2 | 1,640 | 236 | 26.03 s | 63.01 |
| 3 | 1,590 | 235 | 23.39 s | 67.97 |

All three file reads and response checks passed. The median was **63.01 tok/s**, above the 50 tok/s target. The median turn took 26.03 s. This single series used a different Fieldfare build from the v0.2.1 measurements below, with no attempt to match background load. It measures the full Codex turn and cannot establish a speedup attributable to the bridge alone.

## v0.2.1 experimental

The v0.2.1 launcher keeps the path in Codex's system message stable for successive connections to one bridge in the same project and permission mode. Each client starts with an empty directory. Fieldfare still checks the exact token prefix and its retained context. A different project, a change to the conversation or a long response can reduce reuse.

To check the effect, compare `input_tokens - cached_input_tokens` in Codex usage alongside elapsed time. These totals include the initial request and the request after the file read. A confirmation can add a third generation. A high cache hit rate alone does not establish a speedup.

On 20 December 2026, we ran four blocks in the order A, B, B, A on a 32 GB M5 with macOS 27.3, Codex CLI 0.179.0 and AC power. Each block used a fresh server, one warm-up and three timed read-only clients. Both release builds used the same pinned M5 engine (`19b516f4`), weights and workload. All twelve file reads and response checks passed.

| Version | First block, tok/s | Second block, tok/s | Median | Turns ≥ 50 | Median uncached input tokens |
| --- | --- | --- | ---: | ---: | ---: |
| A · v0.2.0 | 43.30, 46.44, 43.65 | 41.81, 42.74, 39.54 | 43.02 | 0/6 | 3,241 |
| B · v0.2.1 | 45.73, 53.96, 49.08 | 50.92, 52.61, 54.42 | 51.77 | 4/6 | 250 |

These are observations under varying load. None of the six pairs met all load criteria. We paired equal turn positions in adjacent blocks, requiring pre-turn CPU idle and GPU usage and in-turn CPU idle to differ by at most 10 percentage points each, in-turn CPU idle of at least 65% and a swap traffic difference of at most 15 MiB/s. A separate idle check required at least 80% CPU idle and at most 15% GPU usage over the ten seconds before a turn. The difference between the two medians cannot be attributed solely to the launcher.

A second run waited until the starting CPU and GPU readings were within ten percentage points of each corresponding baseline turn. All six file reads and response checks passed. The v0.2.0 rates were 40.83, 41.28 and 50.14 tok/s. The v0.2.1 rates were 53.90, 64.59 and 67.71 tok/s. All three pairs still missed the CPU idle floor during generation. Two also missed the swap criterion. The measurements show that v0.2.1 can exceed 50 tok/s on this workload. They do not establish sustained throughput or a matched-load speedup.

## v0.2.0 experimental

On 20 December 2026 we tested two isolated release builds on a 32 GB M5 with macOS 27.3, Swift 6.4.4, Rust 1.93.0 and Codex CLI 0.179.0. Both used the same 4-bit Gemma 4 26B-A4B IT, DFlash, Metal and 32,768-token window. The test build reused the verified bilingual ranking from the existing installation. The v0.1.0 engine digest starts with `a3ceb342`, the local candidate with `19b516f4`. Other applications were active. The battery was discharging and the power source changed during testing. The historical AC results below are a separate experiment.

### Quick read-only check on AC power

On 20 December 2026 we ran the [Codex benchmark](../tests/benchmark.py) on AC power, starting a fresh server and excluding one warm-up per attempt. The v0.1.0 series ran first. The client had to read the input file successfully and return the expected Python markers before a turn could count.

| Build | Individual tok/s | Median tok/s | Outcome |
| --- | --- | ---: | --- |
| v0.1.0 | 53.38, 52.40, 49.26 | 52.40 | 2 of 3 turns reached 50 tok/s |
| v0.2.0 before the tool fix | No valid turn | — | Both attempts stopped at the first timed turn |
| v0.2.0 after the tool fix | 35.74, 36.31, 33.73 | 35.74 | 3 valid reads, 0 of 3 turns reached 50 tok/s |

The v0.1.0 wall times were 28.66, 29.98 and 32.28 seconds (p75 31.13 s). The local reporting wrapper mixed progress messages into its summary, so we recalculated the median from all three saved turn records. Both v0.2.0 attempts failed the benchmark’s file-read or response check. On retry Codex completed the turn without executing a command, and all three Python markers were absent. This blocks a throughput comparison and leaves the 50 tok/s target unverified for the candidate.

Power samples confirmed AC throughout. In the ten seconds before the original three launches, median CPU idle was 74%, 75% and 72%, and median GPU utilization was 32%, 33% and 39%, respectively. None met the idle criteria of ≥80% CPU idle and ≤15% GPU utilization. This quick check covered read-only use with background load. It did not retest the write-enabled profile.

A separate reproduction showed a missing `>` in the opening tag of an otherwise complete `exec_command` request. After adding [strict confirmation](api.md#missing-opening-delimiter) and a read-only format example, the first engine start exited before readiness. We relaunched the same build and ran the unchanged benchmark on AC power. Median CPU idle was 77% and GPU utilization was 29% before that launch. The three timed turns completed the file read and returned the required Python markers in 46.89, 42.88 and 57.19 seconds (p75 52.04 s). The 50 tok/s threshold was missed. Background load varied, so the difference from v0.1.0 cannot be attributed to the fix alone.

### Context and output checks

Run [the prefill test](../tests/prefill.py) with the [rebuilt engine](../optimizations/README.md#verify-and-use). A warm-up precedes the synthetic token arrays. The old server failed with HTTP 500 on the first 4,097-token prompt. The candidate matched both shorter reference output digests and returned eight tokens in every case below. These are individual prefill times, excluding decode.

| Input tokens | Reused tokens | v0.2.0 prefill |
| ---: | ---: | ---: |
| 4,095 | 0 | 9.53 s |
| 4,096 | 0 | 9.05 s |
| 4,097 | 0 | 10.07 s |
| 8,192 | 0 | 17.34 s |
| 8,192 | 8,180 | 0.40 s |
| 8,192 | 7,936 | 1.56 s |
| 8,192, same input replayed cold | 0 | 19.83 s |
| 4,096, rewind outside retained history | 0 | 7.64 s |
| 32,760 | 0 | 103.13 s |

The 7,936-token reuse and its cold replay produced identical output digests. The upstream Swift tests also compared speculative token IDs with plain decoding on a controlled chat prompt. Neither check measures the model’s ability to retrieve information from a long document.

### Reused prefix, five alternating pairs

Each process ingested 4,096 synthetic IDs, then served one warm-up and one measured request with 3,840 shared tokens and a 256-token suffix. Each reply had eight output tokens. Use IDs `1000 + (i * 17 + 9) % 512` for zero-based positions. At position 3,840 add 128 for the warm-up and `128 * (pair + 1)` for the measured request (pairs 1–5). Use streaming `/v1/completions`, temperature zero and seed 42. Time from sending the request until the first nonempty text and the end of the stream. Each pair starts in the opposite order from the last. All ten measured output digests matched.

| Metric | v0.1.0 | v0.2.0 |
| --- | ---: | ---: |
| Elapsed time in pair order, ms | 757 / 1,180 / 646 / 749 / 722 | 655 / 653 / 660 / 671 / 672 |
| Median elapsed time | 749 ms | 660 ms |
| p75 elapsed time | 757 ms | 671 ms |
| Median first text | 641 ms | 568 ms |
| p75 first text | 659 ms | 576 ms |
| Median initial 4,096-token request | 10.05 s | 9.58 s |
| Median peak RSS across process lifetimes | 317.59 MiB | 317.66 MiB |

The candidate was faster in four of five pairs. The 11.8% reduction in median elapsed time cleared the 5% target for this case. First-text p75 improved by 12.6%. Variation in the reference timings, battery discharge and more than 21 GiB of system swap in use limit generalization. Percentiles use inclusive linear interpolation.

### Memory and calibration

The process RSS counter alone does not capture the Metal workload. On pairs 3–5 we also sampled the server's physical footprint using macOS `proc_pid_rusage` after the last reply. Its median dropped from 2,678 to 2,281 MiB. The median lifetime peak, including the cold prompt, changed only from 2,810 to 2,803 MiB. Neither peak metric demonstrated the alternative 256 MiB peak reduction target.

For a 256-token suffix after 3,840 cached tokens, the scratch and feature buffers request 44.39 MiB instead of 627.69 MiB. The larger sliding draft history adds 63.50 MiB, leaving a **519.80 MiB reduction in requested capacity** across these buffers. The allocator may temporarily retain old and new storage. A cold 32,760-token input uses about 1,056 MiB for draft features alone. The target KV cache stays in FP16.

Before the final history fix, an exploratory build tested four (maximum drafts, initial candidates) settings in forward and reverse order. Each pass included 128 output tokens each of code, French prose and JSON after warm-up. The two (6, 32,768) runs differed on code even at temperature zero. Timings varied widely. We kept (6, 32,768) and removed the calibration overrides. The other pairs were (4, 32,768), (6, 24,576) and (6, 16,384).

### Codex under load

These are functional checks using one warm turn per build and permission profile. Each turn completed one successful file read and returned the required Python markers. Answer lengths and digests differed. We did not execute generated code.

| Profile | v0.1.0 output / duration | v0.2.0 output / duration | v0.1.0 → v0.2.0 |
| --- | ---: | ---: | ---: |
| Read-only | 1,628 / 48.33 s | 1,832 / 50.19 s | 33.69 → 36.50 tok/s |
| Workspace write | 1,643 / 39.72 s | 1,619 / 42.99 s | 41.37 → 37.66 tok/s |

The bridge reported 3,324 of 6,332 input tokens reused in read-only mode and 3,519 of 6,571 with write access. The old bridge always reported zero. The write-enabled sample took 8.2% longer, beyond the 5% tolerance in this single observation. These samples cannot establish a median or qualify the candidate. A repeat on stable AC power with the full benchmark above is required to assess the 50 tok/s target.

### Streaming and text parity

We ran the same three 512-token Responses prompts after the Codex turns and again with fresh processes. Each sequence started with a warm-up and an arithmetic check. One weather tool was advertised and remained unused. Values below are single observations of client throughput from first to last text (511 intervals). The orders were v0.2.0 first after Codex and v0.1.0 first on fresh processes.

| Task | After Codex, v0.1.0 → v0.2.0 | Fresh, v0.1.0 → v0.2.0 | Matching characters from the start, fresh |
| --- | ---: | ---: | ---: |
| Code | 54.18 → 25.96 tok/s | 44.81 → 57.60 tok/s | 970 |
| French prose | 32.54 → 24.71 tok/s | 31.79 → 40.61 tok/s | 508 |
| JSON | 56.94 → 32.59 tok/s | 46.04 → 57.75 tok/s | All 1,322 |

JSON and the arithmetic check matched across builds. Code and prose differed across builds and between sessions of the same build. Even the fresh-process warm-ups differed after 205 characters. These observations cannot isolate a single cause or demonstrate long-output parity. The speed ranking reversed between the two runs. Keep this candidate experimental.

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

The external Fieldfare build used local changes to the draft vocabulary and expert selection, with up to six draft tokens per step. The [v0.1.0 build recipe](https://github.com/bukowski777/litorne/blob/v0.1.0/optimizations/README.md) reproduces these changes. Weights remain separate. A stock engine can produce different timings and text.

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

## How does Gemma compare with frontier models?

On the December 2026 [Epoch Capabilities Index](https://epoch.ai/data-insights/naive-eci-frontier), Gemma 4 26B-A4B scores **141.7 points**, behind GPT-6.2 Astra (170.9) and Claude Fable 5.2 (172.4). This index combines multiple evaluations. It cannot predict how often an agent will solve tasks in your repository.

On LiveCodeBench v6 programming problems, [Google reports 77.1%](https://deepmind.google/models/gemma/gemma-4/) for this model with *Thinking* enabled. [Fieldfare disables it by default](https://github.com/zw5/ane-fieldfare/blob/c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82/Sources/ANEFieldfareHotpath/Tokenization/Tokenizer.swift#L258-L286). Neither score measures the 4-bit setup used here.
