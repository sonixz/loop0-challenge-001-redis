# Loop 002 — Public benchmark repository + official stage progress · L0 Builder Lab #001 — Redis Python

> Mission rendered by loop0 · 2026-12-21 · save as `loops/002-mission.md` before building
> Project: `l0-builder-lab-001-redis-python` · Loop: `loop-002` · Repository: existing — inspect before changing · Size: medium

## Objective
Turn the public repository into a rigorous Loop Zero benchmark (Benchmark 001 / Redis): what the project and challenge are, why and with what tools it is done, and how it is measured by CodeCrafters versus independently; while pushing official CodeCrafters stage progress as far as the browser stage gate allows, without claiming any stage the official tester has not passed.

## Request (user’s words)
> C'est un benchmark pour Loop Zero. On teste la méthode avec des challenges ouverts... c'est quoi le projet? c'est quoi le challenge? Pourquoi et avec quoi on le fait? Et comment on est mesuré par rapport à CodeCrafters.

## The promise — mandatory
The product's promise makes these mandatory. They are in scope even if the loop is small.

- Every 'passed' in the scorecard links to a committed log; official (CodeCrafters) and independent results are never merged into one number.
- Public landing content contains no private CodeCrafters remote, session ids, prompts, directives or governance settings.

## Decisions
### Confirmed by the user — requirements
- **Benchmark subject:** The Loop Zero method is measured, not AI vs human or speed; no comparative claims without baselines — Owner directive 2026-12-20.
- **Metrics:** Process metrics (human gates, retries, submits, deviations) reported separately from software correctness (official / independent stages) — Owner directive.
- **No invented numbers:** Cost, tokens and wall-clock left as 'not measured' unless captured by a tool — Owner directive.

### Assumed — revisit if the environment says otherwise
- **Landing vs appendix:** Internal agent rules (CLAUDE.md, LOOP.md, loops/) stay in the repo as appendices, linked from docs, not from the README hero — Keeps evidence and the Loop0 record intact while the landing page explains the benchmark.
- **Go:** The owner's Loop 002 directive is taken as the go to build — The directive asks to build, commit and push in this loop.

## Carried over — not finished
These items were not completed according to the previous report. They are not done.

- Official codecrafters test and submit for stages #rg2 to #yz1, then update the report and logs
- Secret scanner (gitleaks) as a pre-commit hook
- Blocker: CodeCrafters stage progression needs the owner's 'Mark step as complete' click in the browser for each stage
- Run check not executed last loop: gitleaks

## Scope
- Inspect current main, the CodeCrafters checkout and the running watcher; retry official codecrafters test and submit for stage 2; record the result.
- README rewrite: branded, English, purpose, challenge, why Redis, scope (7 core of 124 stages, 12 extensions), tech stack roles, architecture Mermaid, two-column scorecard, methodology, validity limits, progress, quick start, roadmap.
- docs/: VISION.md, PRODUCT.md, ARCHITECTURE.md, BENCHMARK.md (method and criteria), EVIDENCE.md (testing and logs), decisions/ ADRs; CHANGELOG.md; CONTRIBUTING update; reproducible runner script.
- Move internal agent notes out of the landing content; keep attribution and evidence in appendices.
- Regression: independent harness under Python 3.12 and 3.14; Mermaid lint; link check; privacy audit.
- Second Brain: directive, decisions, journal, card update.

## Out of scope
- Redis extension stages (RDB, replication, streams, transactions...).
- The separate video/deck session, any media branch, and the live Loop Zero website.
- Changing Loop 001's mission or report.

> Note added at save time (agent): loop0 warned that the out-of-scope video session might conflict with the privacy promise. It does not: the promise applies to this repository's landing content, which is fully in scope; the video session is a different repository.

## Loop contract
Follow the loop described in `LOOP.md` at the repository root: **Mission** → **Discover** → **Plan** → **Build** → **Validate** → **Document** → **Report**. If `LOOP.md` is missing, say so in your report and follow these steps anyway.

## Acceptance criteria
- [ ] Experience: A newcomer understands from the first screen of the README: what Benchmark 001 is, what the Redis challenge is, and the current official vs independent score.
- [ ] Experience: Quick start: clone, run the server, run the tests with one command each, standard library only.
- [ ] Experience: Every public link in the repository opens (HTTP 200 or a valid in-repo path).
- [ ] README first screen shows benchmark name, challenge, and a scorecard with separate Official (CodeCrafters) and Independent columns that match the logs.
- [ ] No stage 2-7 is shown as officially passed unless a committed CodeCrafters log shows 'Test passed' for it.
- [ ] All Mermaid blocks pass loop0 lint_diagrams.
- [ ] All external links return HTTP 200 (or a documented redirect) and all relative links resolve.
- [ ] Privacy grep finds no private remote path, progress id, session URL or token in the repository tree.
- [ ] Independent harness passes on Python 3.12 and 3.14 via the runner script.
- [ ] Loop 001 mission and report are left unchanged.
- [ ] Real use: the product used the way its user will use it (not only through tests that call the code directly), with screenshots or transcripts in the devlog; what is handed to the user to use (a link, a command, a password) is tried exactly as it is written to them; if that cannot run here, the check is `not_run`, carried over and named in the summary.
- [ ] This mission is saved as `loops/002-mission.md` and the report as `loops/002-report.json`.
- [ ] The project documents listed in `LOOP.md` and their diagrams are updated wherever this loop changed what they describe.
- [ ] If the devlog standard is on: `devlog/loop-002.html` tells this loop and is linked from `devlog/index.html`.

## Risks and unknowns
- The browser stage gate may still block official stages 2-7 for this whole loop.
- The course overview page is client-rendered; only the header counts (124 stages, 7 core, 12 extensions) were verified.

## Honest reporting
The honest reporting rules in `LOOP.md` apply: a test is `passed` only if you ran it and saw it pass; anything not executed is `not_run`. Only the user accepts a loop.

## Report
Write `loops/002-report.json` (format in `LOOP.md`), starting from these values, then give the user a short summary. Do not add a status or acceptance field.

```json
{
  "schemaVersion": "loop0.report/1",
  "projectId": "l0-builder-lab-001-redis-python",
  "loopId": "loop-002"
}
```
