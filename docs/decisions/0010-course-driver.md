# 0010 · One course driver over an extension list, with every finished extension as regression

Status: **assumed** (agent) · Date: 2026-12-21

**Context.** Once the gate was delegated ([ADR 0009](0009-delegated-web-confirmation.md)), the remaining 106 stages could run unattended. The checkpoint runner ([ADR 0007](0007-checkpoint-stage-runner.md)) does one step per call and needs an allow-list per run.

**Decision.** [`scripts/extensions.tsv`](../../scripts/extensions.tsv) lists each extension with its harness and stages, in course order. [`scripts/run_course.sh`](../../scripts/run_course.sh) walks that list, starting from a named extension. For each extension it writes a small step script and calls [`scripts/run_extension.sh`](../../scripts/run_extension.sh). That script loops through the runner and the gate click. Before each official call, the runner re-runs the core harness, the Lists harness and the harness of every extension already finished, so a regression stops the run before CodeCrafters sees it. The run stops at the first `FAILED` or `BLOCKED` outcome, or when the stage does not move. It is resumed by hand, after a fix, with `run_course.sh <extension>`.

**Alternatives.**
- One run per extension started by the agent each time (workable, but slower and noisier).
- A single allow-list of all 117 extension stages (rejected: per-extension state files keep the evidence readable).

**Consequences.** The run stopped three times, and each stop was right to happen:
- **#MX3:** the paywall filter matched the Redis command `SUBSCRIBE` echoed by the tester. The filter now reads only CodeCrafters' own messages.
- **#HV4:** an independent RDB check was broken by a WSL clock jump. The margins are now an hour.
- **#WS7:** the end of the course.

No stop was retried blindly.
