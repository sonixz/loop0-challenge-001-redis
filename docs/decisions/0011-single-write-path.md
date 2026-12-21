# 0011 · Versioned store and a single write path under one reentrant lock

Status: **assumed** (agent) · Date: 2026-12-21

**Context.** Several extensions need to see every write: `WATCH` (Transactions), propagation to replicas and `WAIT` (Replication), and the append-only file (AOF). `EXEC` must apply a queued batch atomically.

**Decision.**
- `STORE` is a dict subclass that bumps a per-key version on every set, delete or pop. `WATCH` records versions; `EXEC` aborts if any changed.
- Write commands are named in one set, `WRITE_COMMANDS`. `run()` applies them under `STORE_LOCK`, then appends them to the AOF, then propagates them to replicas, all in one place.
- `STORE_LOCK` is an `RLock`, because `EXEC` replays queued commands while already holding it.
- `BLPOP` is left out of `WRITE_COMMANDS` because it may block. Holding the lock while blocked would stall every client. A review found this deadlock before the official run.

**Alternatives.** Hooks in each command handler (rejected: easy to miss one). A global queue with a single writer thread (rejected: more machinery than the tests need).

**Consequences.** One place decides what counts as a write. A new write command must be added to `WRITE_COMMANDS`, or it will not reach the AOF, the replicas or `WATCH`.
