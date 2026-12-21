# Architecture

Last reviewed: 2026-12-21 · Covers: the benchmark setup (two repositories, tools, evaluator), the stage runner, and the Redis server in `solution/app/main.py`. Decisions: [docs/decisions](decisions/).

## 1. Context: who touches what

```mermaid
flowchart TB
  owner(["Owner"])
  subgraph local["Owner's workstation"]
    am["Agent Manager GD<br/>orchestrator"]
    cc["Claude Code<br/>implementation agent"]
    sub[("Submission repo<br/>private CodeCrafters checkout")]
    show[("Showcase repo<br/>this repository")]
  end
  l0["Loop0 MCP<br/>missions, report checks, diagram lint"]
  sb["Second Brain MCP<br/>decisions, journals"]
  ccx["CodeCrafters<br/>git host + remote tester"]
  gh["GitHub<br/>public showcase"]

  owner -->|directs, accepts loops| am
  owner -->|stage gate click| ccx
  am -->|launches| cc
  cc <-->|tools| l0
  cc -->|proposes entries| sb
  cc -->|edits, commits| sub
  cc -->|mirrors code, logs, docs| show
  sub -->|"codecrafters test / submit"| ccx
  ccx -->|tester output| cc
  show -->|git push| gh
```

**What it shows.** There are two repositories with separate remotes. The private submission repository talks only to CodeCrafters. The showcase repository talks only to GitHub. The agent copies `app/main.py` and the redacted logs from one to the other by hand. Nothing syncs automatically: CodeCrafters' "Publish to GitHub" is deliberately off ([ADR 0001](decisions/0001-separate-repositories.md)).

**Why it matters.** The submission repository's remote URL is a private credential. Keeping the repositories apart means the public history cannot leak it, and a one-way sync cannot overwrite the documentation.

**What it leaves out.** Permissions and keys, which Agent Manager handles, and the owner's approval flow in Second Brain.

## 2. Server components

```mermaid
flowchart LR
  client(["TCP client<br/>tester, redis-cli, nc"]) --> acc["accept loop<br/>main()"]
  acc -->|one thread per connection| hc["handle_client<br/>recv buffer"]
  hc --> p["parse_command<br/>RESP array or inline"]
  p -->|"args or wait for more bytes"| hc
  p --> ex["execute<br/>strings and lists"]
  ex <--> st[("STORE<br/>key: value or list, deadline<br/>guarded by one lock")]
  ex <--> wq[("WAITERS<br/>key: FIFO of blocked BLPOP clients")]
  ex -->|RESP reply| client
```

**What it shows.** The accept loop starts a daemon thread per connection ([ADR 0002](decisions/0002-thread-per-connection.md)). Each thread keeps a byte buffer. `parse_command` either returns one complete command and the leftover bytes, or says "not complete yet", so split and pipelined input both work ([ADR 0003](decisions/0003-buffered-resp-parser.md)). `execute` is a plain dispatch on the upper-cased command name. The store is a dict of `key → (value, deadline)` behind one lock, where a value is either bytes or a Python list ([ADR 0004](decisions/0004-lazy-expiry-monotonic-clock.md), [ADR 0008](decisions/0008-one-keyspace-fifo-blpop.md)). A `BLPOP` on an empty list parks the client thread on a `threading.Event` in a per-key FIFO queue. `RPUSH`/`LPUSH` replies with the new length, then hands elements to the oldest waiters.

**What it leaves out.** Error paths. They are listed under [Known limits](#known-limits).

## 3. Sequence: expiry stage, as the tester exercises it

```mermaid
sequenceDiagram
  participant T as Tester
  participant H as Client thread
  participant S as Store
  T->>H: SET foo bar PX 100
  H->>S: store bar with deadline now plus 100 ms
  H-->>T: +OK
  T->>H: GET foo
  H->>S: read foo, deadline not reached
  H-->>T: bulk string bar
  Note over T: waits about 200 ms
  T->>H: GET foo
  H->>S: deadline passed, delete foo
  H-->>T: null bulk string
```

**What it shows.** Expiry is lazy: nothing runs in the background, and a key is checked and deleted when it is read. Deadlines use a monotonic clock, so a change of system time cannot revive or kill keys.

## 4. Stage workflow with the gate

```mermaid
sequenceDiagram
  participant A as Agent
  participant R as Submission repo
  participant C as CodeCrafters
  participant O as Owner
  A->>C: codecrafters task, read current stage
  A->>R: implement stage, commit
  A->>A: independent harness
  A->>C: codecrafters test
  C-->>A: tester log, pass or fail
  A->>C: codecrafters submit, push and test
  C-->>A: pass, then mark step as complete in browser
  O->>C: confirms the stage in the web app
  A->>C: codecrafters task, next stage visible
```

**What it shows.** Every step except one is automated. The agent can run ahead with independent checks, but official progress waits for a confirmation in the CodeCrafters web app. In this run the owner confirmed stage 1, and the course then advanced through the remaining core stages within a minute ([BENCHMARK § The stage gate](BENCHMARK.md#the-stage-gate)).

## 5. Stage runner: one checkpoint step

```mermaid
flowchart TD
  A["codecrafters task<br/>read current stage"] --> B{"In allow-list?"}
  B -->|no| X1["BLOCKED<br/>nothing run"]
  B -->|yes| C{"Failed too often?"}
  C -->|yes| X2["BLOCKED<br/>needs a person"]
  C -->|no| D["Independent checks<br/>core + extension"]
  D -->|fail| X3["FAILED"]
  D -->|pass| E["codecrafters test"]
  E -->|"paid or unclear output"| X4["BLOCKED"]
  E -->|fail| X3
  E -->|"pass, no --submit"| P["PASSED"]
  E -->|"pass, --submit"| F["codecrafters submit"]
  F --> G["re-read stage<br/>3 bounded reads"]
  G -->|unchanged| GA["GATE<br/>confirm in web app"]
  G -->|"next stage allowed"| N["NEXT"]
  G -->|"next stage not allowed"| SE["SCOPE_END"]
```

**What it shows.** [`scripts/stage_runner.py`](../scripts/stage_runner.py) does exactly one step per call and records it in a checkpoint file (`logs/lists/runner-state.json`) with redacted logs. Every exit is an explicit outcome. The coding agent changes code between calls, and a person confirms the gate. There is no background polling, and a stage outside the allow-list is never tested or submitted ([ADR 0007](decisions/0007-checkpoint-stage-runner.md)). Loop 003 used [`scripts/lists_step.sh`](../scripts/lists_step.sh), which pins the 11 Lists stages.

**What it leaves out.** Code generation itself, which the agent does between steps, and the web-app confirmation.

## Known limits

These are outside what stages 1–7 test. They are left as submitted so that the mirrored code stays identical to the graded code.

- A command with a missing argument (e.g. `ECHO` alone) or a non-numeric `PX`/`EX` raises in the client thread and **closes that connection**, where Redis would answer `-ERR`. Other clients are unaffected (observed 2026-12-21).
- Unknown commands return `-ERR unknown command '<name>'`.
- Expired keys that are never read again stay in memory: there is no active expiry sweep.
- `BLPOP` takes one key. Multi-key `BLPOP` is not implemented, and neither are `RPOP`, `LINDEX` or `LTRIM`.
- If a client disconnects while blocked in `BLPOP`, its waiter stays queued until it times out. With timeout 0 it can swallow one pushed element. This comes from reading the code; it is not tested.
- No persistence, no `CONFIG`, no auth. The server listens on `localhost` only.
- A thread per connection is fine for tests and a few clients; an event loop would scale better ([ADR 0002](decisions/0002-thread-per-connection.md)).
