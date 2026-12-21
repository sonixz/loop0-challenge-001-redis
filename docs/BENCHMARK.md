# Benchmark method

Last reviewed: 2026-12-21 · Applies to: Benchmark 001 (Redis, core stages 1–7)

## Question

> Can the Loop Zero method take an open, externally graded challenge from an empty repository to officially passing stages, with every claim backed by evidence, and what does it cost in human gates and retries?

The subject is the **method**: a coding agent working in loops, with missions, two layers of checks, committed evidence and human acceptance. The subject is not the model's raw skill, and not a contest between people and AI.

## Unit and scope

- **Unit of evaluation:** one challenge stage, as defined by CodeCrafters.
- **Scope:** the 7 core stages of *Build your own Redis*, plus the Lists extension (11 stages) from Loop 003. The course has 124 stages; the other 11 extensions are out of scope.
- **Fixed inputs:** the CodeCrafters starter repository, the stage instructions as shown by `codecrafters task`, Python standard library only.

## Two measurements

| | Official | Independent |
|---|---|---|
| Who runs it | CodeCrafters' remote tester | `tests/independent_stages.py`, our harness |
| What decides "passed" | The tester prints `Test passed` for that stage | Every check of that stage returns the expected bytes |
| Where it runs | CodeCrafters infrastructure, Python 3.14 buildpack | Local machine, Python 3.12.3 and 3.14.7 |
| Strength | External and authoritative; we do not control it | Runs any time, covers stages the gate still locks, adds edge cases (5 concurrent clients, case-insensitive options, `EX`) |
| Weakness | Gated by a human click; tests only the current and previous stages | Written by the same agent that wrote the server (shared blind spots) |

The two are **never added together**. A stage counts toward the benchmark score only when it has an official pass in a committed log.

## Criteria

1. **Correctness (software).** Official stages passed out of 7. The independent score is reported next to it, separately.
2. **Evidence integrity.** Every "passed" links to a committed log. Logs are ANSI-stripped, carry the CLI version and UTC time, and are redacted. Loop reports are machine-checked by Loop0 (`validate_report`) for claims made without evidence.
3. **Process (method).** Counted from logs and git history, never estimated:

| Process metric | Definition | Value so far |
|---|---|---|
| Official test runs | `codecrafters test` invocations | 9: 1 baseline failure on the untouched starter, 6 passing runs, 1 `--previous` run (core 7/7 passed, #MH6 failed before Lists existed), 1 failure on #MH6 before Lists existed |
| Official submits | `codecrafters submit` invocations | 6: 5 passed, 1 failed on #MH6 before Lists existed (Loop 002 watcher) |
| Failed official attempts on in-scope stages | Tester failures caused by code we had declared ready | 0 |
| Runs that waited in the non-Turbo queue | Runs printing "You are in queue" | 6 (every run that reached the Lists extension stage #MH6) |
| Human stage-gate actions | Browser confirmations requested by CodeCrafters | At least 1 so far (the owner, stage 1). One more is pending on #MH6. No tool records the exact count. |
| Human code contributions | Lines of solution or test code written by a person | 0 |
| Agent-side defects caught before the tester | Independent-check failures that led to a fix | 1 (a harness bug, not a server bug: see [REPORT](../REPORT.md#incidents)) |
| Stage commits | Commits in the submission repository, one per stage | 6 (stages 2 and 3 share one) |

4. **Privacy.** The tree contains no private repository path, progress id, session URL or token (`scripts/privacy_check.sh`).

**Not measured:** wall-clock effort, tokens and money. The session does not expose them in a form we can verify, so no figure is given.

## The stage gate

After a passing `codecrafters submit`, the CLI prints "Mark step as complete in your browser". The current stage (shown by `codecrafters task`) moves only on the CodeCrafters side. The CLI cannot target a later stage: `codecrafters test` only offers `-previous`. So:

- the agent can **write and independently check** every stage on its own;
- **official** progress depends on the CodeCrafters web app, where only the account owner can act.

What happened in this run (from the logs and the watcher's timestamps, UTC, 2026-12-21):

| Time | Observation |
|---|---|
| 01:39:47 | Stage 1 submit passed; current stage stays #JM1 |
| 01:51:51–01:52:01 | After the owner reported clicking for stage 1, a new test and submit still run #JM1 only |
| 01:54:17 | Current stage is #RG2; test and submit pass (#JM1, #RG2) |
| 01:54:42 | Current stage has moved on; the run is centred on #QQ0 and passes #JM1, #RG2, #WY1, #ZU2, #QQ0 |
| 01:55:09 | Current stage is #MH6 (Lists extension); #LA7 and #YZ1 are now listed as previous stages |
| 01:58:32 | `codecrafters test --previous`: all 7 core stages pass; #MH6 fails (not implemented) |

Loop 003, Lists extension, run by `scripts/stage_runner.py`:

| Time | Observation |
|---|---|
| 02:14:11 | #MH6: independent checks pass, then test and submit pass (after a queue wait). The submit also re-runs all 7 core stages: all pass |
| 02:14 + 3 re-reads, 5 s apart | Current stage still #MH6: runner outcome **GATE** |
| 02:16:03 | Still #MH6, two minutes after the passing submit |

**Established.** A passing `submit` does not by itself move the course to the next stage. CodeCrafters asks for "Mark step as complete in your browser", and the stage waits for it: twice for stage 1, and once for #MH6.
**Not established.** In Loop 002 the stage moved from #RG2 to #MH6 in under a minute. Whether CodeCrafters auto-advanced then, or the owner confirmed several stages quickly, is not recorded.

### Can the full course run unattended?

Everything except the gate can be automated with documented commands (`task`, `test`, `test --previous`, `submit`):

- **Human gate:** observed for stage 1 and #MH6, and expected for every stage. If it holds, the rest of the course needs about 116 more confirmations, so a full run needs the owner in the loop, stage by stage.
- **Access:** CodeCrafters' docs say running tests and submitting "requires access to the stage you're attempting". Without a membership, access covers the first two base stages, plus all stages of challenges "currently offered for free". The course page says Redis is free this December, so access after that is not guaranteed.
- **Queueing:** extension runs without Turbo can wait in a queue ("Turbo test runners busy. You are in queue."). All 6 runs that reached #MH6 did. Time per stage is therefore not a fair metric.
- **No shortcut:** the CLI cannot target a later stage, and the docs describe no unattended stage confirmation. Undocumented endpoints and browser automation are out of bounds for this benchmark.

The practical shape is **agent-ahead, human-paced**. The agent builds and independently checks stages ahead of the gate. The owner confirms in the web app. Then one runner step per stage turns "independent" into "official". The runner stops on anything ambiguous.

The benchmark reports this gate rather than working around it. Driving the owner's logged-in browser, or calling undocumented APIs, would weaken the result.

## Validity limits

- **One run, one challenge, one language.** No variance estimate and no baseline. Results describe this run only.
- **Shared author.** The independent harness and the server come from the same agent; the official tester is the only independent judge.
- **Tester visibility.** Our understanding of what the tester checks comes from the stage instructions and its logs, not from its source code.
- **Environment drift.** Local Python (3.12/3.14) and CodeCrafters' buildpack (Python 3.14) differ in patch level and OS.
- **Course drift.** The stage texts and the tester can change; the logs record CLI v54 and dates.

## Reproducibility

- Independent: `scripts/run_independent.sh` (Python 3, tested on 3.12 and 3.14; port 6379 free).
- Official: requires your own CodeCrafters repository. Copy `solution/app/main.py` into its `app/main.py`, then run `codecrafters test` and `codecrafters submit`, confirming the stage in the web app when asked. See [EVIDENCE](EVIDENCE.md#reproduce).
