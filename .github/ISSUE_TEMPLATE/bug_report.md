---
name: Bug report
about: Report a reproducible Litorne defect using synthetic data
title: "[Bug] "
labels: bug
assignees: ""
---

<!-- This issue is public. Do not include credentials, private prompts, user data or full logs. Use SECURITY.md for a vulnerability. -->

## What happened?

Describe the observed behavior and what you expected instead.

## Minimal reproduction

List the smallest steps that reproduce the problem. Use a temporary project and synthetic files.

## Environment

- Litorne commit or release
- macOS version
- Apple chip and memory
- Rust version
- Python version
- Codex CLI version
- Fieldfare revision or compatible backend
- Model and quantization
- Permission mode, read-only or `--workspace-write`

## Evidence

Paste only the relevant error, status code or sanitized event. Replace home-directory paths and remove secrets, prompts and unrelated output.

## Performance details

Complete this section only for a performance regression. Include the exact workload, warm-up method, per-run results, median, GPU load and other active inference processes.

## Additional context

Add any detail needed to distinguish the defect from a setup or compatibility problem.
