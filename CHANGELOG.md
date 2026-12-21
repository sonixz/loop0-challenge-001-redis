# Changelog

## Loop 003 — 2026-12-21

- `scripts/stage_runner.py`: checkpoint-driven, single-step official runner with an allow-list and explicit outcomes; `scripts/lists_step.sh` pins the 11 Lists stages.
- Lists extension implemented (`RPUSH`, `LPUSH`, `LRANGE`, `LLEN`, `LPOP [count]`, `BLPOP` with timeout): 11 commits, 11/11 independent; `tests/independent_lists.py`.
- **Official: #MH6 passed** test and submit, and its submit re-ran all 7 core stages. The course did not advance without a web-app confirmation (`GATE`).
- **Lists 11/11 official** after the owner delegated web-app confirmations to the agent (`scripts/gate_click.js`); course total 18/124.
- Docs: Lists scorecard, the answer to "can the full course run unattended?", runner architecture, ADR 0007–0008.

## Loop 002 — 2026-12-21

- Repositioned the repository as **Loop Zero Builder Lab · Benchmark 001 — Redis**: new README with scorecard, docs for vision, product, architecture, benchmark method and evidence, and six decision records.
- `scripts/run_independent.sh`: reproducible independent run on Python 3.12 and 3.14. `scripts/privacy_check.sh`: tree scan for private paths, session URLs and token shapes.
- **Official: all 7 core stages pass on the CodeCrafters tester** (`codecrafters test --previous`). Stages 2–5 also passed through `submit` once the owner had confirmed stage 1 in the web app.
- New logs: `stage-01-jm1-*-2`, `stage-02-rg2-*`, `stage-05-qq0-*`, `official-core-stages-1-7-test-previous`, and `ext-lists-mh6-*` (an out-of-scope extension stage, failed).

## Loop 001 — 2026-12-21

- Redis server for core stages 1–7 (Python standard library), one commit per stage in the submission repository.
- Official: stage 1 passed (test and submit). Independent harness: 7/7 on Python 3.12.3 and 3.14.7.
- First README, report, redacted logs, Loop0 mission and report.
