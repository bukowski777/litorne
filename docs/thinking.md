# Thinking on demand

[← Litorne](../README.md) · [Setup](setup.md) · [API](api.md) · [Security](../SECURITY.md)

Thinking lets Gemma reason privately before it answers. It is off by default. In our [task tests](benchmark.md#v030-task-success) it solved about as many tasks and took nearly twice as long. Try it for a comparison or a design question rather than for a quick edit.

It needs the [M5 engine profile](../optimizations/README.md), which adds the Thinking template and its budget to Fieldfare. [Link that build](setup.md#link-your-installation) first. An older engine returns an error.

```sh
./launch.py --backend ./examples/fieldfare --thinking
./launch.py --backend ./examples/fieldfare --thinking 'Compare these two algorithms and explain your choice.'
./launch.py --backend ./examples/fieldfare --thinking-budget 512
```

With a [running server](api.md), use `./launch.py --connect --thinking`. Permissions stay the same. Restart the client without the flag to return to normal mode.

## What it costs

Hidden tokens count toward the output budget of 8,192 tokens per request. `--thinking-budget` turns Thinking on and limits it to `512`, `1024` or `2048` tokens. When tools are available, Litorne sets aside 512 tokens for a possible retry.

| Budget used in full | Left for the answer or the tool call |
| ---: | ---: |
| 512 | 7,168 |
| 1,024 | 6,656 |
| 2,048 | 5,632 |

Without tools, the first pass has all 8,192 tokens, reasoning included. A confirmation or a retry shares the budget of its request. Each new request, including the one that follows a tool result, starts a new budget. See the [API contract](api.md#contract) for the exact rules and the reported counters.
