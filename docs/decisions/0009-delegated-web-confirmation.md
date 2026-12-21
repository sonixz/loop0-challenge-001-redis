# 0009 · Web-app confirmation delegated to the agent, in a browser window the owner signed in to

Status: **confirmed** (owner) · Date: 2026-12-21

**Context.** After most passing submits, CodeCrafters only moves to the next stage once someone clicks "Mark stage as complete" in the web app ([BENCHMARK § The stage gate](../BENCHMARK.md#the-stage-gate)). The CLI cannot do it. In Lists, 9 of 11 passing submits waited there, and the owner did not want to click every one of 124 stages.

**Decision.** The agent opened a visible Chromium window with a temporary profile and a debugging port bound to `127.0.0.1`. The owner signed in there themselves; the agent never saw or stored credentials and never read cookies. [`scripts/gate_click.js`](../../scripts/gate_click.js) then connects to that window and clicks the button for one stage, with guards:

- the stage is on the run's allow-list;
- the page shows "Tests passed!";
- no subscription or payment wording appears, otherwise it stops with no retry;
- every click is appended to `logs/<extension>/gate-clicks.jsonl`;
- after the click the runner re-reads the stage with the CLI and stops if it did not move.

When the run ended, the window was closed and its profile deleted.

**Alternatives.**
- The owner clicks every stage (rejected by the owner).
- An undocumented API call to mark the stage (rejected: out of bounds for this benchmark).
- Reusing the owner's everyday browser profile (rejected: the agent would get access far beyond one site).

**Consequences.** 114 confirmations by the agent, 106 of them in a row from Streams to ACL with no person involved. The run stays inside the site's own controls: the same button a person would click, on a session the person opened. A paywall-wording filter needs care: see [ADR 0010](0010-course-driver.md) for the `SUBSCRIBE` false positive.
