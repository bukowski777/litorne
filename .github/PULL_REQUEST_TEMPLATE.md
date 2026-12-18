## Summary

Describe the user-visible change and why it belongs in Litorne.

## Security boundaries

List any effect on file access, network access, authentication, tool validation, sandbox profiles, backend trust or secret handling. Write “No change” when none applies.

## Verification

List the commands and scenarios you ran. Use synthetic data for permission and tool tests.

## Performance

For a performance-sensitive change, include individual samples and the median from the documented workload. Otherwise write “Not performance-sensitive.”

## Checklist

- [ ] The change is focused and contains no credentials, private data, model weights or generated engine binaries.
- [ ] Read-only remains the default. Any `--workspace-write` change preserves workspace confinement, secret-path denials, disabled tool networking and rejected permission overrides.
- [ ] Tests cover the success path and relevant refusals or failures.
- [ ] Documentation and security notes match the implemented behavior.
- [ ] New dependencies are necessary, locked and checked for licensing and advisories.
- [ ] I have the right to submit this contribution under the Apache 2.0 license.
