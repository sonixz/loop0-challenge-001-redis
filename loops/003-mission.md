# Loop 003 — Lists extension with a checkpoint-driven stage runner · L0 Builder Lab #001 — Redis Python

> Mission rendered by loop0 · 2026-12-21 · save as `loops/003-mission.md` before building
> Project: `l0-builder-lab-001-redis-python` · Loop: `loop-003` · Repository: existing — inspect before changing · Size: medium

## Objective
Find out, with documented tools only, whether CodeCrafters stages can be progressed without a per-stage browser click; build a small, safe, checkpoint-driven stage runner (one step per call, allow-list, stop conditions); use it to take the Redis Lists extension (11 stages, #MH6 to #XJ7) through independent and official checks, with core-stage regression on every step; report only what the tester proves.

## Request (user’s words)
> Owner asks whether the complete CodeCrafters Redis course (124 TOTAL stages, 7 passed, 117 remaining) can be run autonomously, versus needing manual click per stage, and wants a practical approach to benchmark Loop Zero. [...] You already have owner instruction to start Loop 003 on Lists; do that within the established method, using scope of Lists ONLY and regression safeguards; do not try to implement all 117 stages or incur premium costs. Build or document an extensible safe checkpoint-driven stage runner architecture as a small proof of concept if feasible [...] Stop on ambiguity, repetitive failure, user approval, paid features or out-of-scope extension, and report what is actually proven. [...] Tell me whether Lists has started and if there is a browser gating issue.

## The promise — mandatory
The product's promise makes these mandatory. They are in scope even if the loop is small.

- Every official 'passed' links to a committed CodeCrafters log; independent and official results stay separate.
- The runner never submits on a stage outside its allow-list, never polls, and stops on paid-feature or access messages.
- No private CodeCrafters remote path or progress id in the public repository.

## Decisions
### Confirmed by the user — requirements
- **Scope:** Lists extension only (11 stages); no other extension — Owner instruction for Loop 003.
- **Costs:** No paid membership or Turbo; stop if a stage needs it — Owner: do not incur premium costs.

### Assumed — revisit if the environment says otherwise
- **Runner shape:** One step per invocation, driven by the coding agent; no background polling — Replaces the Loop 002 watcher that submitted on an out-of-scope stage.
- **Keyspace:** One keyspace holding strings and lists; BLPOP on a single key with FIFO waiters — Matches Redis semantics needed by the stages; multi-key BLPOP not tested.

## Carried over — not finished
These items were not completed according to the previous report. They are not done.

- Secret scanner (gitleaks) in a pre-commit hook or CI
- Harden the stage watcher with an allow-list of slugs
- Return -ERR on missing or invalid arguments
- Rendered check of the Mermaid diagrams on GitHub
- Owner decision: count LA7/YZ1 without a dedicated submit

## Scope
- Research documented CodeCrafters behaviour: CLI usage docs, task/test/submit, membership/turbo pages; no undocumented APIs, no browser automation.
- scripts/stage_runner.py: single-step runner with allow-list, checkpoint file, redacted logs, stop conditions (out of scope, repeated failure, paid/access message, unchanged stage = gate, ambiguity).
- Implement Lists stages MH6, TN7, LX4, SF6, RI1, GU5, FV6, EF1, JP1, EC3, XJ7 in order, one commit per stage in the submission repo.
- tests/independent_lists.py plus core regression on every step.
- Update README scorecard, BENCHMARK, ARCHITECTURE, EVIDENCE, ADR, REPORT, CHANGELOG concisely.
- Second Brain: directive, findings, journal, card.

## Out of scope
- The other Redis extensions and the remaining ~106 stages.
- Any paid plan, Turbo, browser automation, undocumented API.
- Video session, media branch, live Loop Zero site.

> Note added at save time (agent): loop0 warned that keeping the other extensions out of scope might conflict with the runner promise. It does not: the runner's allow-list is the mechanism that keeps every other extension out of scope.

## Loop contract
Follow the loop described in `LOOP.md` at the repository root: **Mission** → **Discover** → **Plan** → **Build** → **Validate** → **Document** → **Report**. If `LOOP.md` is missing, say so in your report and follow these steps anyway.

## Acceptance criteria
- [ ] Experience: One command runs one checkpoint step and prints a single outcome word (NEXT, GATE, SCOPE_END, FAILED, BLOCKED) with the reason.
- [ ] Experience: The owner can tell from the README scorecard which Lists stages are official, which independent, and whether a browser click is needed.
- [ ] Each Lists stage is shown as officially passed only with a committed CodeCrafters log, otherwise with its exact blocker.
- [ ] After every official submit the runner records whether the current stage advanced without a browser action.
- [ ] Core stages 1-7 still pass (independent every step; official via test --previous at the end).
- [ ] The runner refuses to act on a slug outside the Lists allow-list (demonstrated).
- [ ] Privacy check passes; Mermaid lint passes; links resolve.
- [ ] Real use: the product used the way its user will use it (not only through tests that call the code directly), with screenshots or transcripts in the devlog; what is handed to the user to use (a link, a command, a password) is tried exactly as it is written to them; if that cannot run here, the check is `not_run`, carried over and named in the summary.
- [ ] This mission is saved as `loops/003-mission.md` and the report as `loops/003-report.json`.
- [ ] The project documents listed in `LOOP.md` and their diagrams are updated wherever this loop changed what they describe.
- [ ] If the devlog standard is on: `devlog/loop-003.html` tells this loop and is linked from `devlog/index.html`.

## Risks and unknowns
- Extension test runs without membership may queue (observed on MH6).
- Free access to Redis may be time-limited ('free this December' on the course page).
- Each stage may need a browser confirmation; then official progress stops at the first Lists stage.

## Honest reporting
The honest reporting rules in `LOOP.md` apply: a test is `passed` only if you ran it and saw it pass; anything not executed is `not_run`. Only the user accepts a loop.

## Report
Write `loops/003-report.json` (format in `LOOP.md`), starting from these values, then give the user a short summary. Do not add a status or acceptance field.

```json
{
  "schemaVersion": "loop0.report/1",
  "projectId": "l0-builder-lab-001-redis-python",
  "loopId": "loop-003"
}
```
