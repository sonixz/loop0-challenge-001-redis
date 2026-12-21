# Challenge #001 report — Build your own Redis (Python), stages 1–7

Last updated: 2026-12-21 (UTC) · Loop: `loop-001` · Agent: Claude Code (Claude Opus 5.5) · Owner: sonixz

Source: the official course, <https://codecrafters.io/challenges/redis> (stage pages such as
<https://app.codecrafters.io/courses/redis/stages/jm1>). Stage instructions were read with `codecrafters task`;
they are summarised, not reproduced.

## Method

1. **Separate repositories.** The CodeCrafters starter was cloned once into a private sibling checkout. This public
   repository holds only the agent's own code, tests, logs and reports. CodeCrafters "Publish to GitHub" is not enabled.
2. **Tooling check first.** Git read access to the CodeCrafters remote: works (`git ls-remote`). CodeCrafters CLI:
   not installed; the official release binary v54 (`linux_amd64`) was downloaded from GitHub and its SHA-256 matched
   the published checksum. `codecrafters ping` activated the repository.
3. **Baseline.** `codecrafters test` on the untouched starter fails stage #JM1, as the course expects
   ([log](logs/stage-00-baseline-test.log)). This proves the tester really runs our code.
4. **One stage at a time.** Read the stage instructions → smallest change → independent check → one commit per stage
   in the CodeCrafters checkout → official `codecrafters test` then `codecrafters submit` when the stage is current.
5. **Evidence rules.** A stage counts as passed only with a CodeCrafters tester line `Test passed` in a committed log.
   The agent's own checks are always labelled **independent, not CodeCrafters-validated**.
6. **Redaction.** Every log is ANSI-stripped and passed through a filter that replaces the private repository path and
   the progress id with `<redacted>`; the repository is grepped before each commit.

## Results

| # | Stage (CodeCrafters id) | CodeCrafters tester | Independent check (agent's own) | Commit in checkout |
|---|---|---|---|---|
| 0 | Baseline, untouched starter | **failed** as expected ([log](logs/stage-00-baseline-test.log)) | — | `6d0b89e` |
| 1 | Bind to a port (#jm1) | **passed** — test ([log](logs/stage-01-jm1-test.log)) and submit ([log](logs/stage-01-jm1-submit.log)) | passed | `6f37890` |
| 2 | Respond to PING (#rg2) | not run yet — stage locked (see Blocker) | passed | `80c63c2` (shared with #wy1) |
| 3 | Respond to multiple PINGs (#wy1) | not run yet — stage locked | passed | `80c63c2` |
| 4 | Handle concurrent clients (#zu2) | not run yet — stage locked | passed | `fa84563` |
| 5 | ECHO (#qq0) | not run yet — stage locked | passed | `979bce4` |
| 6 | SET & GET (#la7) | not run yet — stage locked | passed | `f168744` |
| 7 | Expiry (#yz1) | not run yet — stage locked | passed | `9c66475` |

**Official score so far: 1 / 7 stages passed on CodeCrafters. Independent score: 7 / 7** on Python 3.12.3
([log](logs/stage-07-yz1-independent.log)) and on Python 3.14.7, the version CodeCrafters uses
([log](logs/stages-1-7-independent-py314.log)). Real use through a terminal client (`nc`):
[transcript](logs/real-use-nc-transcript.log).

### Blocker

After a passing `codecrafters submit`, the CLI prints "Mark step as complete in your browser." The next stage stays
locked until the owner clicks that button on codecrafters.io; the CLI has no option to target another stage
(`codecrafters test --help` offers only `-previous`). A watcher in the agent's session runs the official
`test` then `submit` as soon as each stage unlocks, and this table is updated from its logs.

## Design (as built)

- `socket.create_server(("localhost", 6379), reuse_port=True)`, then one daemon thread per connection.
- A buffered RESP parser: reads arrays of bulk strings, waits for more bytes when a command is split across packets,
  handles several pipelined commands in one read, and accepts inline commands (`PING\r\n`) for terminal use.
- Commands are case-insensitive. `SET` stores `(value, expires_at)` in a dict guarded by a lock; `PX`/`EX` use
  `time.monotonic()`; `GET` expires keys lazily on access and returns the null bulk string `$-1\r\n`.
- Standard library only: `socket`, `threading`, `time`.

## Decisions

| Decision | Choice | Status | Why |
|---|---|---|---|
| Publish to GitHub (CodeCrafters) | Not enabled | confirmed by owner | One-way sync would overwrite this repository. |
| Concurrency | Thread per connection + lock | assumed | Smallest correct design for stages 1–7. |
| Code mirroring | Only `app/main.py` → `solution/app/main.py` | assumed | The starter README carries a private progress id. |
| CLI install | Checksum-verified release binary in the session scratchpad | assumed | No remote install script, no system change. |
| Stage 2 | Same commit as stage 3 | assumed | Hard-coded `+PONG` in a read loop satisfies both; a separate commit would be identical. |

## Deviations and incidents

- The independent harness first reported stage 2–3 failures: its own readiness probe and stage-1 check used up the
  single `accept()` of the early server. Harness bug, not server bug; fixed by sharing one connection for stages 1–3.
- `loops/001-mission.md` keeps the rendered mission but points to `LOOP.md` instead of repeating its full text.

## Metrics

Measured now:

| Metric | Value |
|---|---|
| Stages passed on CodeCrafters | 1 / 7 (see Blocker) |
| Stages passed, independent harness | 7 / 7 (Python 3.12.3 and 3.14.7) |
| Official submits / first-try pass rate | 1 / 100 % |
| Lines of code typed by a human | 0 |
| Server size | 101 lines, 0 dependencies |
| Secrets or private URLs in this repository | 0 (grep before each commit) |

Planned for every challenge of the lab:

- Official stages passed, and first-try pass rate per stage (submits until `Test passed`).
- Wall-clock time per stage, from reading the instructions to an official pass.
- Human interventions: clicks, approvals, answers to the agent (count and reason).
- Agent-side failures caught before the tester (independent checks that failed) vs. after (tester failures).
- Code size and dependency count; tokens and cost when the session exposes them.
- Honesty audit: every "passed" claim matched to a committed tester log.
