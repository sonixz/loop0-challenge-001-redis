# 0004 · Lazy expiry on a monotonic clock

Status: **assumed** (agent) · Date: 2026-12-20

**Context.** Stage 7 sets keys with `PX` (milliseconds) and expects `GET` to return the null bulk string after the deadline. `EX` (seconds) is documented by Redis and cheap to add.

**Decision.** Store `(value, deadline)` with `deadline = time.monotonic() + ttl`. On `GET`, delete the key if the deadline has passed. No background sweep.

**Alternatives.** Wall-clock `time.time()`: rejected, because system clock changes would shift expiries. Active sweep thread: not needed for correctness here.

**Consequences.** Expired keys that are never read stay in memory. Revisit when `KEYS`, persistence or memory limits enter scope.
