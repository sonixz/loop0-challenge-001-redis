# 0002 · One thread per connection

Status: **assumed** (agent) · Date: 2026-12-20

**Context.** Stage 4 requires concurrent clients. The stage text allows threads or an event loop.

**Decision.** `socket.accept()` in a loop, with one daemon `threading.Thread` per connection and a single `threading.Lock` around the key space.

**Alternatives.** `selectors` event loop (closer to real Redis, single-threaded, no lock), or `asyncio` (clean, but more code for a byte-exact protocol). Both are more code than the stage requires.

**Consequences.** Simple and correct for the tester and a few clients. One OS thread per client limits scale. Revisit if a later stage (e.g. blocking commands or replication) makes an event loop simpler.
