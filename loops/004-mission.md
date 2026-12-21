# Loop 004 — Streams extension (TYPE, XADD, XRANGE, XREAD) in autonomous mode · L0 Builder Lab #001 — Redis Python

> Mission rendered by loop0 · 2026-12-21 · save as `loops/004-mission.md` before building
> Project: `l0-builder-lab-001-redis-python` · Loop: `loop-004` · Repository: existing — inspect before changing · Size: medium

## Objective
Take the Streams extension (13 stages, #CC3 to #XU1) through independent and official CodeCrafters checks, with core and Lists regression on every step, in the autonomous mode the owner authorised: runner submits, and the agent confirms the web-app gate in the browser window the owner signed in to. Report only what the tester proves.

## Request (user’s words)
> « mais je veoudrais pas cliquer a chaque fois. je peux te logguer et tu clique et controlle les 124 test de facon autonome? » … « oui, autonome jusqu'à la fin du gratuit » … « ok continue jusqu'à la fin du gratuit »

## The promise — mandatory
The product's promise makes these mandatory. They are in scope even if the loop is small.

- Every official 'passed' links to a committed CodeCrafters log; independent and official results stay separate.
- The runner and the gate clicker act only on allow-listed stages, never poll, and stop on paywall or access wording.
- No private CodeCrafters remote path, progress id, cookie or credential in the public repository.

## Decisions
### Confirmed by the user — requirements
- **Mode:** Autonomous until the free access ends; the agent confirms gates in the owner's signed-in browser window — Owner directive 2026-12-21: « oui, autonome jusqu'à la fin du gratuit ».
- **Costs:** No paid membership or Turbo — Owner: free access only.

### Assumed — revisit if the environment says otherwise
- **Stream storage:** A Stream object (list of (id tuple, fields)) in the same STORE; one Condition-free wake-up via the existing waiter pattern — Smallest change that keeps one keyspace and the TYPE command simple.
- **Loop acceptance:** Loops run back to back; the owner accepts them afterwards — Consequence of the autonomous mode.

## Carried over — not finished
These items were not completed according to the previous report. They are not done.

- Secret scanner (gitleaks) in a pre-commit hook or CI
- Return -ERR on missing or invalid arguments
- BLPOP waiter cleanup on client disconnect
- Rendered check of the Mermaid diagrams on GitHub
- Owner acceptance of Loops 002 and 003

## Scope
- Implement Streams stages CC3, CF6, HQ8, YH3, XU6, ZX1, YP1, FS1, UM0, RU9, BS1, HW1, XU1 in order, one commit per stage in the submission repo.
- tests/independent_streams.py: independent harness for every Streams stage, cumulative.
- scripts/streams_step.sh: runner wrapper with the Streams allow-list; gate clicks logged in logs/streams/gate-clicks.jsonl.
- Mirror the final solution into solution/; update scorecard, timeline, evidence, report.

## Out of scope
- Any extension other than Streams in this loop (the next one gets its own loop)
- Paid features
- Undocumented CodeCrafters APIs

## Loop contract
Follow the loop described in `LOOP.md` at the repository root: **Mission** → **Discover** → **Plan** → **Build** → **Validate** → **Document** → **Report**. If `LOOP.md` is missing, say so in your report and follow these steps anyway.

## Acceptance criteria
- [ ] Each Streams stage has a committed official submit log reporting it passed, or the report says where and why the run stopped.
- [ ] Independent harness passes core, Lists and Streams on Python 3.12 and 3.14.
- [ ] privacy_check.sh passes before every push.
- [ ] README scorecard and STATUS match runner-state.json.
- [ ] Real use: the product used the way its user will use it (not only through tests that call the code directly), with screenshots or transcripts in the devlog; what is handed to the user to use (a link, a command, a password) is tried exactly as it is written to them; if that cannot run here, the check is `not_run`, carried over and named in the summary.
- [ ] This mission is saved as `loops/004-mission.md` and the report as `loops/004-report.json`.
- [ ] The project documents listed in `LOOP.md` and their diagrams are updated wherever this loop changed what they describe.
- [ ] If the devlog standard is on: `devlog/loop-004.html` tells this loop and is linked from `devlog/index.html`.

## Risks and unknowns
- Free access ends (page shows about 22 hours left at 02:33 UTC)
- The web page could change and the gate clicker misfire: it checks the stage, the 'Tests passed!' banner and paywall wording before clicking

## Honest reporting
The honest reporting rules in `LOOP.md` apply: a test is `passed` only if you ran it and saw it pass; anything not executed is `not_run`. Only the user accepts a loop.

## Report
Write `loops/004-report.json` (format in `LOOP.md`), starting from these values, then give the user a short summary. Do not add a status or acceptance field.

```json
{
  "schemaVersion": "loop0.report/1",
  "projectId": "l0-builder-lab-001-redis-python",
  "loopId": "loop-004"
}
```
