# 0007 · Checkpoint-driven stage runner instead of a watcher

Status: **assumed** (agent) · Date: 2026-12-21

**Context.** In Loop 002 a polling watcher ran the official test and submit whenever the current stage changed. It stopped on one final slug, so when the course jumped to an extension it submitted on an out-of-scope stage. The owner asked for no fragile, unchecked polling or auto-submission.

**Decision.** `scripts/stage_runner.py` does one step per call: read the stage, check the allow-list and failure count, run the independent checks, run the official test, optionally submit, re-read the stage a bounded 3 times, log, append to a checkpoint file, and print one outcome (`NEXT`, `PASSED`, `SCOPE_END`, `GATE`, `FAILED`, `BLOCKED`). Paid or access wording in tester output, unclear verdicts and repeated failures stop it. Logs are redacted with generic patterns, so no private value is stored in the script.

**Alternatives.** A background watcher (rejected: acts without a decision point). A full loop that also calls the coding agent (deferred: needs an approval point per stage anyway, because of the web-app gate).

**Consequences.** Someone, normally the coding agent, must call it once per stage. Demonstrated: refusal outside the allow-list, a baseline failure stopping before any official call, `GATE` after the #MH6 submit, and `PASSED` in test-only mode.
