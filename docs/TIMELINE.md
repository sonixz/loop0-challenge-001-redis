# Timeline — Benchmark 001 (Redis)

The key moments of the run, in order, with evidence. All times are UTC on 2026-12-21. This is the source for a future presentation. Each moment states one fact and links its proof.

| # | Time | Moment | Evidence |
|---|---|---|---|
| 1 | before 01:39 | Empty showcase repository; CodeCrafters starter cloned into a separate private repository; official CLI v54 downloaded and checksum-verified | [ADR 0001](decisions/0001-separate-repositories.md), [ADR 0006](decisions/0006-cli-from-verified-release.md) |
| 2 | 01:39:30 | **Baseline:** the untouched starter fails stage 1, proving the tester really runs our code | [log](../logs/stage-00-baseline-test.log) |
| 3 | 01:39:47 | **Stage 1 passes** test and submit. The CLI says "Mark step as complete in your browser", and the course does not move | [log](../logs/stage-01-jm1-submit.log) |
| 4 | 01:40–01:42 | Stages 2–7 built one commit at a time, checked by our own harness. A harness bug (not a server bug) is caught and fixed | [REPORT § Incidents](../REPORT.md#incidents) |
| 5 | 01:45 | First public report: 1/7 official, 7/7 independent, shown as two separate scores | commit `13bf6fd` |
| 6 | 01:51–01:52 | The owner confirms stage 1 in the web app; a new test and submit still run stage 1 only | [log](../logs/stage-01-jm1-submit-2.log) |
| 7 | 01:54:17–01:55:09 | The course then advances from stage 2 to the Lists extension in under a minute; stages 2–5 pass through submit | [BENCHMARK § The stage gate](BENCHMARK.md#the-stage-gate) |
| 8 | 01:55 | A polling watcher submits on an out-of-scope stage (#MH6) and fails. It is stopped, and the lesson leads to an allow-list | [REPORT § Incidents](../REPORT.md#incidents) |
| 9 | 01:58:32 | **All 7 core stages pass** in one official `test --previous` run | [log](../logs/official-core-stages-1-7-test-previous.log) |
| 10 | 02:00–02:02 | Repository repositioned as a benchmark: separate official and independent scorecards, method, architecture, decisions | commits `46e35b8`, `990aa03` |
| 11 | 02:12–02:19 | **Checkpoint stage runner** built: one step per call, allow-list, explicit outcomes. Demonstrated refusing an out-of-scope stage and stopping before any official call on a baseline failure | [ADR 0007](decisions/0007-checkpoint-stage-runner.md), [demo logs](../logs/lists/demo/) |
| 12 | 02:14:11 | **#MH6 (Lists 1) passes** officially; runner outcome `GATE`: the course waits for a web-app confirmation | [state](../logs/lists/runner-state.json) |
| 13 | 02:14–02:18 | All 11 Lists stages built ahead of the gate, one commit each, 34/34 independent checks | [EVIDENCE](EVIDENCE.md#lists-extension--stage-runner-loop-003) |
| 14 | 02:24–02:26 | After the owner's confirmation, MH6 and TN7 advance on their own (`NEXT`) | [state](../logs/lists/runner-state.json) |
| 15 | 02:27–02:30 | LX4 and SF6 pass but wait at the gate. The owner asks whether all 124 stages can run unattended | [BENCHMARK § Can the full course run unattended?](BENCHMARK.md#can-the-full-course-run-unattended) |
| 16 | 02:33 | The owner signs in to CodeCrafters in a separate browser window that the agent can drive. The agent never sees credentials. The page shows "22 hours left" of free access | — |
| 17 | 02:34:54 | **First gate confirmed by the agent** (#SF6), with guards: the stage must match the CLI and the allow-list, and no paywall wording | [click log](../logs/lists/gate-clicks.jsonl) |
| 18 | 02:36–02:37 | RI1 and GU5 go submit → `GATE` → agent click → next stage, without a person | [click log](../logs/lists/gate-clicks.jsonl) |
| 19 | ~02:37 | The owner authorises autonomous progress until the free access ends | Second Brain (owner directive) |
| 20 | 02:38–02:44 | FV6, EF1, JP1, EC3, XJ7 each go submit → `GATE` → agent click. **Lists 11/11 official; course total 18/124** | [state](../logs/lists/runner-state.json), [click log](../logs/lists/gate-clicks.jsonl) |
