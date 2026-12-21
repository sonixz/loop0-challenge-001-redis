# 0008 · One keyspace for strings and lists; FIFO hand-off for BLPOP

Status: **assumed** (agent) · Date: 2026-12-21

**Context.** The Lists extension adds list values and a blocking pop. The oldest blocked client must be served first.

**Decision.** Lists live in the same `STORE` as strings (`value` is bytes or a Python list). Using the wrong type returns `WRONGTYPE`. An emptied list is deleted. `BLPOP` on an empty list appends a `Waiter` (an event and a slot) to a per-key `deque`, and waits with the timeout (`0` = forever). A push records the reply length first, then hands elements to the oldest waiters under the same lock. A timed-out waiter removes itself under the lock, then re-checks that it was not served in the meantime.

**Alternatives.** A separate dict for lists (rejected: would allow a string and a list under one key). A `Condition` that wakes every waiter to race for the element (rejected: breaks FIFO order).

**Consequences.** Correct order and no lost wake-ups, checked 5 times in a row on Python 3.14. Single-key `BLPOP` only. A disconnected waiter is not cleaned up early (see [ARCHITECTURE § Known limits](../ARCHITECTURE.md#known-limits)).
