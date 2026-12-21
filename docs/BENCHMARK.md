# Benchmark method

Last reviewed: 2026-12-21 · Applies to: Benchmark 001 (Redis, core stages 1–7)

## Question

> Can the Loop Zero method take an open, externally graded challenge from an empty repository to officially passing stages, with every claim backed by evidence, and what does it cost in human gates and retries?

The subject is the **method**: a coding agent working in loops, with missions, two layers of checks, committed evidence and human acceptance. The subject is not the model's raw skill, and not a contest between people and AI.

## Unit and scope

- **Unit of evaluation:** one challenge stage, as defined by CodeCrafters.
- **Scope:** the 7 core stages of *Build your own Redis* (of 124 stages in the course; the 12 extensions are out of scope).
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
| Official test runs | `codecrafters test` invocations | 7: 1 baseline failure on the untouched starter, 5 passing runs, 1 `--previous` run that passed all 7 core stages (and failed the out-of-scope #MH6) |
| Official submits | `codecrafters submit` invocations | 5: 4 passed (stages 1, 1, 2, 5), 1 failed on the out-of-scope extension stage #MH6 |
| Failed official attempts on core stages | Tester failures of stages 1–7 caused by our code | 0 |
| Out-of-scope official runs | Runs on stages beyond the 7 core stages | 2 (#MH6 test and submit, made by our watcher before it was stopped: see [REPORT](../REPORT.md#incidents)) |
| Human stage-gate actions | Browser confirmations requested by CodeCrafters | At least 1 (reported by the owner for stage 1); the exact number is not recorded by any tool |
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

**Established:** the first confirmation had to come from the owner. Afterwards, the stage moved from #RG2 to #MH6 in under a minute.
**Not established:** whether CodeCrafters advanced automatically after passing submits, or the owner clicked several times. #LA7 and #YZ1 have no submit run of their own; their official evidence is the `--previous` run.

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
