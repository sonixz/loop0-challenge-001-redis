# Evidence and testing

Last reviewed: 2026-12-21

## Log format

Every file in [`logs/`](../logs/) is the raw output of one command, with:

- a first line `# CodeCrafters CLI v54 · mode: … · commit: … · utc: …`. `commit` is the submission repository's HEAD **before** the command ran (a `submit` then creates its own commit, named in the log body);
- ANSI colour codes removed, and `\r` stripped;
- the private repository path and the progress id replaced by `<redacted>`.

Independent logs start with `PASS`/`FAIL` lines and end with a `SUMMARY independent (not CodeCrafters-validated)` line.

## Inventory

### Official — CodeCrafters tester

| Log | Command | Result | What it proves |
|---|---|---|---|
| [stage-00-baseline-test.log](../logs/stage-00-baseline-test.log) | `test` on the untouched starter | #JM1 failed (expected) | The tester really runs our code, and a failure is visible |
| [stage-01-jm1-test.log](../logs/stage-01-jm1-test.log) · [submit](../logs/stage-01-jm1-submit.log) | `test`, `submit` | #JM1 passed | Stage 1 officially passed |
| [stage-01-jm1-test-2.log](../logs/stage-01-jm1-test-2.log) · [submit-2](../logs/stage-01-jm1-submit-2.log) | `test`, `submit` with the full stage 2–7 code | #JM1 passed, nothing else run | The current stage had not moved yet |
| [stage-02-rg2-test.log](../logs/stage-02-rg2-test.log) · [submit](../logs/stage-02-rg2-submit.log) | `test`, `submit` | #RG2, #JM1 passed | Stage 2 officially passed |
| [stage-05-qq0-test.log](../logs/stage-05-qq0-test.log) · [submit](../logs/stage-05-qq0-submit.log) | `test`, `submit` | #QQ0, #ZU2, #WY1, #RG2, #JM1 passed | Stages 3–5 officially passed |
| [ext-lists-mh6-test.log](../logs/ext-lists-mh6-test.log) · [submit](../logs/ext-lists-mh6-submit.log) | `test`, `submit` | #MH6 failed (`RPUSH` not implemented) | Out of scope; recorded for completeness |
| [official-core-stages-1-7-test-previous.log](../logs/official-core-stages-1-7-test-previous.log) | `test --previous` | All 7 core stages passed; #MH6 failed | **All core stages pass on the CodeCrafters tester**, including #LA7 and #YZ1 |

In a plain `test` or `submit` run, the first `Running tests for Stage` line is the current stage, and the stages after it are regression checks of earlier stages. A `--previous` run goes in course order instead, from #JM1 to the current stage.

### Lists extension — stage runner (Loop 003)

Each runner step writes `logs/lists/NN-<slug>-stepK-<independent|test|submit>.log` and appends to [`runner-state.json`](../logs/lists/runner-state.json), the checkpoint record of every step and its outcome.

| Step | Logs | Outcome | What it proves |
|---|---|---|---|
| 1 (`--submit`) | [independent](../logs/lists/01-mh6-step1-independent.log) · [test](../logs/lists/01-mh6-step1-test.log) · [submit](../logs/lists/01-mh6-step1-submit.log) | `GATE` | #MH6 officially passed, with all 7 core stages re-run in the same submit; the current stage did not advance |
| 2 (test only, full Lists code) | [independent](../logs/lists/01-mh6-step2-independent.log) · [test](../logs/lists/01-mh6-step2-test.log) | `PASSED` | The finished Lists code still passes #MH6 and the 7 core stages on the official tester |
| Demo: allow-list | [state](../logs/lists/demo/refusal-state.json) | `BLOCKED` | With an allow-list of `jm1,rg2`, the runner refused #MH6 and ran nothing |
| Demo: baseline | [independent](../logs/lists/demo/01-mh6-independent.log) · [state](../logs/lists/demo/baseline-state.json) | `FAILED` | Before any Lists code, the independent check failed and no official command ran |

### Independent — own harness

| Log | Run | Result |
|---|---|---|
| [independent-core-py3.12.3.log](../logs/independent-core-py3.12.3.log) · [lists](../logs/independent-lists-py3.12.3.log) | `scripts/run_independent.sh --save`, Loop 003 | core 7/7, Lists 34/34 checks |
| [independent-core-py3.14.7.log](../logs/independent-core-py3.14.7.log) · [lists](../logs/independent-lists-py3.14.7.log) | same, Python 3.14.7 | core 7/7, Lists 34/34 checks |
| [independent-py3.12.3.log](../logs/independent-py3.12.3.log) | `scripts/run_independent.sh --save`, Loop 002 | 7/7 |
| [independent-py3.14.7.log](../logs/independent-py3.14.7.log) | same, Python 3.14.7 | 7/7 |
| `stage-0N-*-independent.log` | Loop 001, after each stage was built (stage N checks stages 1..N) | all passed |
| [stages-1-7-independent-py314.log](../logs/stages-1-7-independent-py314.log) | Loop 001, Python 3.14.7 | 7/7 |
| [real-use-nc-transcript.log](../logs/real-use-nc-transcript.log) | A terminal client (`nc`) sending inline commands | PING, ECHO, SET PX, GET, then nil after expiry |

## What the harness checks

[`tests/independent_stages.py`](../tests/independent_stages.py) starts the server as a subprocess and talks raw RESP to it over TCP:

| Stage | Checks |
|---|---|
| 1 | TCP connect to `localhost:6379` |
| 2 | `PING` → `+PONG\r\n` |
| 3 | Three `PING`s on the same connection |
| 4 | Two interleaved connections, then 5 concurrent client threads |
| 5 | `ECHO <random>` → bulk string; mixed-case `eChO` |
| 6 | `SET`/`GET` with random key and value; `GET` of a missing key → `$-1\r\n` |
| 7 | `SET … px 100`, `GET` before and after 200 ms; `SET … EX 10` still present |

Stages 1–3 share one connection, because the early servers accept a single client.

## Regression and audits (Loop 002)

- `scripts/run_independent.sh --save`: 7/7 on Python 3.12.3 and 3.14.7.
- `scripts/privacy_check.sh`: passes on the tree. It was also checked against a planted fake private URL, which it caught.
- Mermaid diagrams: linted with Loop0 `lint_diagrams`.
- Links: every external link fetched; every relative link resolved (see the loop report).

## Reproduce

**Independent:** `scripts/run_independent.sh` from the repository root (port 6379 must be free). [`tests/independent_lists.py`](../tests/independent_lists.py) covers the Lists stages, including FIFO order among blocked `BLPOP` clients and the `BLPOP` timeout window.

**Official:**

1. Start *Build your own Redis* (Python) on codecrafters.io and clone the repository it gives you.
2. Install the CodeCrafters CLI (release binaries on GitHub, `codecrafters-io/cli`).
3. Copy `solution/app/main.py` to `app/main.py`, then run `codecrafters test` and `codecrafters submit`.
4. In the web app, mark the stage as complete; repeat steps 3–4 for each stage.
5. Optional: drive steps 3–4 with `CC_CHECKOUT=<your repo> CODECRAFTERS_CLI=<cli> scripts/lists_step.sh --submit`, one call per stage.
