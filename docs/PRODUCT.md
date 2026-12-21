# Product

Last reviewed: 2026-12-21

The product is the **benchmark record**, a repository a technical reader can trust and reproduce. The Redis server is the challenge artefact inside it.

## Readers

- **Engineers evaluating agent methods.** They want the score, the evidence and the limits, quickly.
- **Builders following the lab.** They want to see how a stage goes from instructions to passing code.
- **The owner.** They accept each loop and compare benchmarks over time.

## One journey: from landing to verification

```mermaid
flowchart LR
  L["README<br/>benchmark + scorecard"] --> S{"Trust the score?"}
  S -->|check| E["Click a log link<br/>tester output"]
  S -->|understand| M["BENCHMARK.md<br/>method and limits"]
  E --> R["Run scripts/run_independent.sh<br/>reproduce locally"]
  M --> A["ARCHITECTURE.md<br/>how the server works"]
  R --> C["Compare with logs/"]
```

**What it shows.** A reader should get from the headline number to its raw evidence in one click, and from there to a local reproduction in one command. Everything else (architecture, decisions, loop records) is depth for readers who want it.

## Experience criteria

- The first screen of the README answers: what the benchmark is, what the challenge is, and the official and independent scores, side by side.
- Each official "passed" links to the tester log that proves it.
- Clone, run and test take one command each, with no dependencies.
- Every link in the repository opens.
