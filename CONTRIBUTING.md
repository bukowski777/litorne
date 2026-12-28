# Contributing to Litorne

Thank you for helping improve Litorne. The project is experimental and sits between a local model, Codex CLI and an external inference engine. Changes should keep those boundaries explicit.

## Before opening an issue

- Search existing issues and test against the current `main` branch.
- Use only synthetic or intentionally public input in reports and reproductions.
- Remove credentials, absolute home-directory paths, prompts, model output and other personal data from logs.
- Report vulnerabilities through the private process in [SECURITY.md](SECURITY.md).
- Report community conduct through [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Development setup

Use the locked Rust dependencies and the system Python used by the launchers.

```sh
cargo build --release --locked
cargo test --release --locked
/usr/bin/python3 -I tests/profile.py
/usr/bin/python3 -I tests/repair.py
/usr/bin/python3 -I tests/returns.py
/usr/bin/python3 -I tests/backend.py
/usr/bin/python3 -I tests/optimizations.py
/usr/bin/python3 -I tests/protocol.py
```

The protocol suite uses a mock backend and requires ports `18086` and `18087` to be free. With Codex CLI installed, run `/usr/bin/python3 -I tests/permissions.py` to check actual filesystem and network restrictions against that mock. Follow [docs/setup.md](docs/setup.md) before running the real-model checks in `tests/codex.py` and the benchmark. For engine changes, [build the M5 profile](optimizations/README.md) and run `/usr/bin/python3 -I tests/prefill.py --backend ./examples/fieldfare` with the server stopped.

For [optional engine changes](optimizations/README.md), verify the patches on the pinned Fieldfare commit, compare the bundled vocabulary digest and run the Swift tests. The Python optimization tests use synthetic data and a local Git repository.

## Permission changes

Read-only tools remain the default. The optional `--workspace-write` mode may write only inside the selected project workspace. It must keep tool networking disabled, keep known secret paths denied and reject model-generated permission overrides.

Test permission changes in a temporary directory containing synthetic files. Cover the intended write and explicit refusals for a parent directory, `.env`, credentials directories, `.git` and network access. Never use a contributor’s working project as a destructive test fixture.

## Pull requests

Keep each pull request focused. Explain the user-visible result, the security boundary affected and how you verified it. Update the README, API documentation or security policy when behavior changes.

Run the narrow tests while developing, followed by the applicable release build and integration tests. Performance-sensitive changes should use the reproducible workload in [docs/benchmark.md](docs/benchmark.md). Record the machine, software versions, number of samples, individual results and median. Do not weaken the 50 tokens/s threshold or alter the workload to obtain a passing result.

Dependencies should be necessary, locked and reviewed for licensing and known advisories. Do not add generated weights, compiled engines, model checkpoints, private corpora or credentials to the repository.

By submitting a contribution, you confirm that you have the right to provide it under the project’s [Apache 2.0 license](LICENSE).
