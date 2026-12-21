# 0003 · Buffered RESP parser from stage 5

Status: **assumed** (agent) · Date: 2026-12-20

**Context.** Stages 2–4 can answer `+PONG` to any input. Stage 5 (`ECHO`) needs real parsing, and the stage notes recommend a proper RESP parser.

**Decision.** `parse_command(buf)` returns either `(args, rest)` for one complete RESP array of bulk strings, or `(None, buf)` when more bytes are needed. Each connection keeps its own buffer and parses in a loop, which handles split packets and pipelined commands. Inline commands (`PING\r\n`) are accepted for terminal use.

**Alternatives.** Parsing one `recv()` as one command: rejected, because TCP gives no such guarantee and it breaks under pipelining.

**Consequences.** Verified for split and pipelined input (2026-12-21). Malformed input is not rejected with `-ERR` (see [ARCHITECTURE § Known limits](../ARCHITECTURE.md#known-limits)).
