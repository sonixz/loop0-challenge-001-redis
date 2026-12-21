# Decision records

Short records in the usual ADR shape (context, decision, alternatives, consequences). Status: **confirmed** = decided by the owner; **assumed** = chosen by the agent with no owner decision yet, open to revision.

| # | Decision | Status |
|---|---|---|
| [0001](0001-separate-repositories.md) | Separate submission and showcase repositories; no "Publish to GitHub" | confirmed |
| [0002](0002-thread-per-connection.md) | One thread per connection | assumed |
| [0003](0003-buffered-resp-parser.md) | Buffered RESP parser from stage 5 | assumed |
| [0004](0004-lazy-expiry-monotonic-clock.md) | Lazy expiry on a monotonic clock | assumed |
| [0005](0005-two-measurements.md) | Official and independent results kept separate; evidence rules | confirmed |
| [0006](0006-cli-from-verified-release.md) | CodeCrafters CLI from a checksum-verified release | assumed |
| [0007](0007-checkpoint-stage-runner.md) | Checkpoint-driven stage runner instead of a watcher | assumed |
| [0008](0008-one-keyspace-fifo-blpop.md) | One keyspace; FIFO hand-off for BLPOP | assumed |
| [0009](0009-delegated-web-confirmation.md) | Web-app confirmation delegated to the agent in a window the owner signed in to | confirmed |
| [0010](0010-course-driver.md) | One course driver over an extension list; finished extensions as regression | assumed |
| [0011](0011-single-write-path.md) | Versioned store; single write path under one reentrant lock | assumed |
