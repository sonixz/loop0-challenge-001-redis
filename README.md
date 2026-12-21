<div align="center">

# LOOP ZERO · BUILDER LAB
## Benchmark 001 — Redis

**Can a structured agent method take an open, externally graded engineering challenge from an empty repo to passing stages — and prove every step?**

Challenge: [CodeCrafters · Build your own Redis](https://app.codecrafters.io/courses/redis/overview) · Track: Python · Scope: the 7 core stages + the Lists extension (11 stages)

[Scorecard](#scorecard) · [How it works](#how-the-benchmark-works) · [Method & limits](docs/BENCHMARK.md) · [Architecture](docs/ARCHITECTURE.md) · [Evidence](docs/EVIDENCE.md) · [Report](REPORT.md)

</div>

---

## Scorecard

Two measurements, never merged. **Official** = the CodeCrafters tester ran it on their servers. **Independent** = our own end-to-end checks; useful, but not a CodeCrafters result.

**Course progress, official: 31 of 124 stages** (core 7/7, Lists 11/11, Streams 13/13). Status on 2026-12-21, 03:05 UTC; the autonomous run continues through the remaining extensions, see [STATUS.md](STATUS.md).

### Core stages — 7 / 7 official

| # | Stage | Official — CodeCrafters | Independent |
|---|---|---|---|
| 1 | Bind to a port | **Passed** · [submit](logs/stage-01-jm1-submit.log) | Passed |
| 2 | Respond to PING | **Passed** · [submit](logs/stage-02-rg2-submit.log) | Passed |
| 3 | Respond to multiple PINGs | **Passed** · [submit](logs/stage-05-qq0-submit.log) | Passed |
| 4 | Handle concurrent clients | **Passed** · [submit](logs/stage-05-qq0-submit.log) | Passed |
| 5 | Implement the ECHO command | **Passed** · [submit](logs/stage-05-qq0-submit.log) | Passed |
| 6 | Implement the SET & GET commands | **Passed** · [test](logs/official-core-stages-1-7-test-previous.log) · [submit¹](logs/lists/01-mh6-step1-submit.log) | Passed |
| 7 | Expiry | **Passed** · [test](logs/official-core-stages-1-7-test-previous.log) · [submit¹](logs/lists/01-mh6-step1-submit.log) | Passed |

¹ Stages 6 and 7 were never the *current* stage: the course moved straight past them to the Lists extension. They pass in the `test --previous` run and in the regression part of the #MH6 submit.

### Lists extension — 11 / 11 official

| # | Stage | Official — CodeCrafters | Independent |
|---|---|---|---|
| 1 | Create a list (`RPUSH`) | **Passed** · [submit](logs/lists/01-mh6-step1-submit.log) | Passed |
| 2 | Append an element | **Passed** · [submit](logs/lists/02-tn7-step4-submit.log) | Passed |
| 3 | Append multiple elements | **Passed** · [submit](logs/lists/03-lx4-step5-submit.log) | Passed |
| 4 | List elements, positive indexes (`LRANGE`) | **Passed** · [submit](logs/lists/04-sf6-step6-submit.log) | Passed |
| 5 | List elements, negative indexes | **Passed** · [submit](logs/lists/05-ri1-step7-submit.log) | Passed |
| 6 | Prepend elements (`LPUSH`) | **Passed** · [submit](logs/lists/06-gu5-step8-submit.log) | Passed |
| 7 | Query list length (`LLEN`) | **Passed** · [submit](logs/lists/07-fv6-step9-submit.log) | Passed |
| 8 | Remove an element (`LPOP`) | **Passed** · [submit](logs/lists/08-ef1-step10-submit.log) | Passed |
| 9 | Remove multiple elements | **Passed** · [submit](logs/lists/09-jp1-step11-submit.log) | Passed |
| 10 | Blocking retrieval (`BLPOP`) | **Passed** · [submit](logs/lists/10-ec3-step12-submit.log) | Passed |
| 11 | Blocking retrieval with timeout | **Passed** · [submit](logs/lists/11-xj7-step13-submit.log) | Passed |

Every step is recorded in [`runner-state.json`](logs/lists/runner-state.json). Web-app confirmations: 2 by the owner (stage 1, #LX4); 8 by the agent in a browser window the owner signed in to ([click log](logs/lists/gate-clicks.jsonl)); #MH6 (second submit) and #TN7 advanced on their own. Independent checks: core [3.12](logs/independent-core-py3.12.3.log) · [3.14](logs/independent-core-py3.14.7.log), Lists [3.12](logs/independent-lists-py3.12.3.log) · [3.14](logs/independent-lists-py3.14.7.log).

### Can the whole course run unattended?

**Not with the CLI alone.** The coding, the independent checks, `codecrafters test` and `codecrafters submit` all run without a person. Moving to the next stage often does not: after #MH6 passed its submit, CodeCrafters printed "Mark step as complete in your browser", and the current stage was still #MH6 minutes later. In Lists, 9 of 11 passing submits needed that confirmation. Since 02:33 UTC the owner has delegated it: they signed in to CodeCrafters in a separate browser window, and the agent clicks "Mark stage as complete" there under strict guards ([`scripts/gate_click.js`](scripts/gate_click.js)). Each click is logged and counted. The full analysis, including the free-access and queueing rules, is in [BENCHMARK § The stage gate](docs/BENCHMARK.md#the-stage-gate).

## What this is

**Loop Zero** is a method for running software work with AI coding agents in short, documented loops: a written mission, a build, validation, and a report that a human accepts. The **Builder Lab** tests that method on *open challenges*: public problems with an **external evaluator** we do not control.

Benchmark 001 uses CodeCrafters' *Build your own Redis*. You write a Redis-compatible server from scratch, and CodeCrafters' tester connects to it over TCP and checks the exact bytes it returns, stage by stage.

What is measured is **the method**: did it reach officially passing stages, how many human gates and retries did that take, and is every claim backed by evidence? This is **not** an "AI vs human" contest or a speed record. There is no baseline to compare against yet, so no comparative claim is made.

## The challenge

| | |
|---|---|
| Course | *Build your own Redis* — 124 stages: 7 core stages + 12 extensions (persistence, replication, streams, transactions, …) |
| This benchmark | The **7 core stages**: TCP bind → `PING` → many `PING`s on one connection → concurrent clients → `ECHO` → `SET`/`GET` → key expiry (`PX`/`EX`) |
| Evaluator | CodeCrafters tester (remote), invoked with the official `codecrafters` CLI v54 |
| Language | Python, standard library only (`socket`, `threading`, `time`) |

**Why Redis?** It is small enough to finish and real enough to matter. It has a precise wire protocol (RESP), real concurrency, and time-based behaviour (expiry). Each one is easy to get *almost* right. And an external tester checks behaviour byte for byte, so "done" is decided by someone other than the agent.

## How the benchmark works

```mermaid
flowchart LR
  M["Loop0 mission<br/>(scope, acceptance)"] --> B["Build one stage<br/>(Claude Code)"]
  B --> I["Independent check<br/>own harness"]
  I --> T["codecrafters test<br/>remote tester"]
  T -->|pass| S["codecrafters submit<br/>(stage_runner step)"]
  T -->|fail| B
  S --> G{"Stage gate<br/>web-app confirmation"}
  G -->|next stage opens| B
  S --> E["Redacted logs<br/>+ scorecard"]
  E --> R["Loop report<br/>validated, human-accepted"]
```

Each stage moves from a mission to code, driven one checkpoint at a time by [`scripts/stage_runner.py`](scripts/stage_runner.py), then through **two separate checks** (ours, then CodeCrafters'), into committed evidence. The diamond is the only step the agent cannot take: after a passing submit, CodeCrafters asks for a confirmation in its web app, which only the account owner can give. Details are in [ARCHITECTURE](docs/ARCHITECTURE.md).

### The stack and who does what

| Role | Tool | What it does here |
|---|---|---|
| Method | **Loop0** (method + MCP server) | Renders each loop's mission, checks the loop report for unsupported claims, lints the diagrams. Gives structure; it does not write code. |
| Orchestrator | **Agent Manager GD** | Launches and supervises the agent session and its permissions. |
| Implementation | **Claude Code** (Claude Opus 5.5) | Reads the stage instructions, writes the server, the tests and these documents, and runs the CLI. |
| Knowledge base | **Second Brain** | Keeps the project's decisions, journals and pitfalls. Entries are proposed by the agent and approved by the owner. |
| External evaluator | **CodeCrafters** | Hosts the challenge, runs the official tester, gates stage progression. |
| Owner | sonixz | Sets direction, accepts loops, confirms stage gates in the web app. Writes no code. |

Loop0, Agent Manager and Second Brain are not language models. The only model in the loop is the coding agent.

## Inside the server

About 220 lines in [`solution/app/main.py`](solution/app/main.py), identical to the latest commit of the submission repository (officially graded through #MH6).

- **Concurrency:** one thread per TCP connection; a lock guards the shared key space.
- **Protocol:** a buffered RESP parser. It handles commands split across packets, several pipelined commands per read, and inline commands (`PING\r\n`) typed from a terminal.
- **Commands:** `PING`, `ECHO`, `SET key value [EX s | PX ms]`, `GET`, `RPUSH`, `LPUSH`, `LRANGE`, `LLEN`, `LPOP [count]`, `BLPOP key timeout`. Names and options are case-insensitive.
- **Blocking:** `BLPOP` clients wait on a per-key FIFO queue; a push hands its element straight to the oldest waiter.
- **Expiry:** deadlines use `time.monotonic()`. Keys are removed lazily when read, as Redis does on access.

Known limits are listed in [ARCHITECTURE § Limits](docs/ARCHITECTURE.md#known-limits). For example, a command missing its argument closes the connection instead of returning an error.

## Quick start

Requirements: Python 3 (tested on 3.12 and 3.14), no packages.

```sh
git clone https://github.com/sonixz/loop0-challenge-001-redis.git
cd loop0-challenge-001-redis
cd solution && python3 -m app.main            # server on localhost:6379 (Ctrl-C to stop)
```

In a second terminal, from the repository root:

```sh
printf 'PING\r\nSET k v PX 300\r\nGET k\r\n' | nc -q1 localhost 6379
scripts/run_independent.sh                     # stop the server first: the harness starts its own
```

`scripts/run_independent.sh` runs the core and Lists checks with every Python it finds (3.12 and 3.14 by default) and exits non-zero on any failure. To reproduce the **official** results you need your own CodeCrafters account and repository: see [EVIDENCE § Reproduce](docs/EVIDENCE.md#reproduce).

## Progress and next milestones

- [x] Loop 001 — server for stages 1–7, independent harness, first official pass (stage 1)
- [x] Loop 002 — benchmark documentation, reproducible runner, privacy check, official stages 2–7
- [x] Official: all 7 core stages pass on the CodeCrafters tester (2026-12-21)
- [x] Loop 003 — stage runner, Lists extension built (11/11 independent), #MH6 official
- [x] Official: Lists extension 11/11 (2026-12-21, 02:44 UTC)
- [ ] Autonomous run through further extensions until the free access ends (owner decision, 2026-12-21)
- [ ] Secret scanning with gitleaks in CI
- [ ] Next: another extension or Benchmark 002. The owner will decide.

## Repository map

| Path | Contents |
|---|---|
| [`solution/`](solution/) | The Redis server, mirrored from the CodeCrafters submission repository |
| [`tests/`](tests/) | Independent end-to-end stage checks (standard library only) |
| [`scripts/`](scripts/) | `stage_runner.py` + `lists_step.sh` (checkpoint runner), `run_independent.sh`, `privacy_check.sh` |
| [`logs/`](logs/) | Official tester output and independent runs, ANSI-stripped and redacted |
| [`docs/`](docs/) | [Vision](docs/VISION.md) · [Product](docs/PRODUCT.md) · [Architecture](docs/ARCHITECTURE.md) · [Benchmark method](docs/BENCHMARK.md) · [Evidence](docs/EVIDENCE.md) · [Decisions](docs/decisions/) |
| [`REPORT.md`](REPORT.md) | Benchmark report: results, process metrics, incidents |
| [`loops/`](loops/), [`LOOP.md`](LOOP.md) | The Loop0 record: each loop's mission and machine-checked report |
| [`CHANGELOG.md`](CHANGELOG.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md) | History and how to contribute |

## Attribution and trademarks

Built by the Claude Code agent (Anthropic's Claude Opus 5.5), directed by the repository owner. The challenge, its stage texts and its tester belong to CodeCrafters, Inc.; stage texts are summarised here, not reproduced. Redis is a trademark of Redis Ltd. This project is not affiliated with or endorsed by CodeCrafters or Redis Ltd. No license has been chosen yet: all rights reserved.
