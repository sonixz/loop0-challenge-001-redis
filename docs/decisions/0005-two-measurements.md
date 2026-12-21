# 0005 · Official and independent results kept separate

Status: **confirmed** (owner, 2026-12-20) · Date: 2026-12-20

**Context.** CodeCrafters only tests stages that are unlocked, and unlocking needs a human click in its web app. Our own harness can test everything, but it was written by the same agent as the server.

**Decision.** Two columns everywhere: **Official** (the CodeCrafters tester printed `Test passed`, and the log is committed) and **Independent** (own harness, labelled "not CodeCrafters-validated"). They are never summed. The benchmark score is the official one. Cost, tokens and time are not reported unless a tool measured them.

**Alternatives.** A single "stages done" number: rejected, because it would let independent results pass for official ones.

**Consequences.** The headline score can lag the code. The gap is explained, not hidden ([BENCHMARK § The stage gate](../BENCHMARK.md#the-stage-gate)).
