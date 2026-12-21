# Benchmark 001 report — Redis, core stages

Last updated: 2026-12-21 (UTC) · Loops: [001](loops/001-report.json), [002](loops/002-report.json) · Method: [docs/BENCHMARK.md](docs/BENCHMARK.md)

## Result

| | Official (CodeCrafters) | Independent (own harness) |
|---|---|---|
| Core stages passed | **7 / 7** | **7 / 7** |
| Decisive evidence | [`codecrafters test --previous`](logs/official-core-stages-1-7-test-previous.log): 7 × `Test passed` | [Python 3.12.3](logs/independent-py3.12.3.log) · [Python 3.14.7](logs/independent-py3.14.7.log) |
| Runtime | CodeCrafters' Python 3.14 buildpack | Local Linux (WSL2) |

The current course stage is now #MH6 (*Lists – Create a list*), the first stage of an extension. It fails because lists are not implemented, which is outside this benchmark's scope.

## Per stage

| # | Stage | Official evidence | Independent | Submission commit |
|---|---|---|---|---|
| 0 | Untouched starter (baseline) | failed, as the course expects ([log](logs/stage-00-baseline-test.log)) | — | `6d0b89e` |
| 1 | Bind to a port | submit passed ([log](logs/stage-01-jm1-submit.log)), and in every later run | passed | `6f37890` |
| 2 | Respond to PING | submit passed ([log](logs/stage-02-rg2-submit.log)) | passed | `80c63c2` (shared with 3) |
| 3 | Respond to multiple PINGs | submit passed ([log](logs/stage-05-qq0-submit.log)) | passed | `80c63c2` |
| 4 | Handle concurrent clients | submit passed ([log](logs/stage-05-qq0-submit.log)) | passed | `fa84563` |
| 5 | Implement the ECHO command | submit passed ([log](logs/stage-05-qq0-submit.log)) | passed | `979bce4` |
| 6 | Implement the SET & GET commands | `test --previous` passed ([log](logs/official-core-stages-1-7-test-previous.log)); no submit of its own | passed | `f168744` |
| 7 | Expiry | `test --previous` passed ([log](logs/official-core-stages-1-7-test-previous.log)); no submit of its own | passed | `9c66475` |

The graded code is the stage 7 commit `9c66475`. Later commits on the CodeCrafters remote (`9cb0792`, `4414e13`, `feca5f4`, `14b7603`) are empty commits created by `codecrafters submit`. `solution/app/main.py` is byte-identical to the graded `app/main.py`.

## Process metrics

Definitions are in [BENCHMARK § Criteria](docs/BENCHMARK.md#criteria). Values are counted from logs and git history.

| Metric | Value |
|---|---|
| Official test runs / submits | 7 / 5 |
| Failed official attempts on core stages | 0 |
| Out-of-scope official runs | 2 (#MH6 test and submit, both failed) |
| Human stage-gate actions | at least 1 (owner, stage 1); exact number not recorded |
| Human code contributions | 0 lines |
| Owner directions that started a loop | 2 (Loop 001, Loop 002) |
| Defects caught by independent checks before the tester | 1 (harness bug) |
| Time, tokens, cost | not measured |

## Incidents

1. **Harness false negative (Loop 001).** The first independent run reported stages 2–3 as failing. Cause: the harness's readiness probe, then its stage-1 check, each used up the single `accept()` of the stage 1–3 server. Fix: stages 1–3 share one connection, and the harness waits instead of probing. The server was not at fault.
2. **Stage gate (Loops 001–002).** The current stage stayed on #JM1 through two passing submits, until the owner confirmed it in the web app. It then moved from #RG2 to #MH6 in under a minute. See the timeline in [BENCHMARK § The stage gate](docs/BENCHMARK.md#the-stage-gate).
3. **Watcher ran on an extension stage (Loop 002).** The polling script that runs the official test and submit when a new stage opens was written to stop after #YZ1. The course went from #QQ0 straight to #MH6 without #LA7 or #YZ1 ever being current, so the script ran a test and a submit on #MH6 (both failed) before it was stopped. No code changed. Lesson: stop on any slug outside an explicit allow-list, not on a final slug.
4. **Watcher log names.** The watcher names a log after the stage it saw just before running. One run was named `zu2`, but the stage had already moved to #QQ0. The logs were renamed after the stage each run actually led with.
5. **CLI exit code.** `codecrafters test` exited 0 on the baseline failure (as recorded by our wrapper), so results are read from the `Test passed` / `Test failed` lines, not from the exit code.

## Deviations from the missions

- Loop 001's mission file shortened the embedded `LOOP.md` text to a pointer (noted in the Loop 001 record).
- Stage 2 has no commit of its own: the stage 3 code (a `PONG` loop) satisfies both.
