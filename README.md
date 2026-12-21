# Loop Zero Builder Lab · Challenge #001 — Build your own Redis (Python)

A public, honest log of one AI coding agent working through the first seven core stages of the
[CodeCrafters "Build your own Redis" challenge](https://codecrafters.io/challenges/redis) in Python,
under the owner's direction, with no code typed by a human ("100% vibe coding").

- **Owner / director:** sonixz (gives directions, clicks the browser steps; writes no code).
- **Implementation agent:** Claude Code (model Claude Opus 5.5), working in [Loop0](LOOP.md) loops.
- **Results and evidence:** [REPORT.md](REPORT.md) · raw logs in [`logs/`](logs/) · current state in [STATUS.md](STATUS.md).

## What is in this repository

| Path | What |
|---|---|
| `solution/app/main.py` | The agent's Redis server (Python standard library only), mirrored from the CodeCrafters checkout. |
| `tests/independent_stages.py` | The agent's own end-to-end checks for stages 1–7. **Independent: not CodeCrafters-validated.** |
| `logs/` | CodeCrafters tester output (`*-test.log`, `*-submit.log`) and independent runs (`*-independent*.log`), ANSI-stripped and redacted. |
| `REPORT.md` | Methodology, per-stage pass/fail table, decisions, metrics. |
| `LOOP.md`, `loops/` | The Loop0 way of working, the mission and the loop report. |

The CodeCrafters submission repository is a **separate, private** Git repository; it is not linked or synced to this
one (CodeCrafters "Publish to GitHub" is deliberately not enabled here).

## Run it

Prerequisites: Python 3.8+ (developed with 3.12 and 3.14). No dependencies.

```sh
cd solution
python3 -m app.main          # listens on localhost:6379
```

In another terminal (any Redis client works; `nc` shown here):

```sh
printf 'PING\r\nECHO hello\r\nSET k v PX 300\r\nGET k\r\n' | nc -q1 localhost 6379
```

Supported: `PING`, `ECHO`, `SET key value [EX s | PX ms]`, `GET`. Concurrent clients via one thread per connection.

## Test it

```sh
python3 tests/independent_stages.py solution 7
```

It starts the server, runs the stage 1–7 checks and prints `SUMMARY ... 7/7 stages passed`. Port 6379 must be free.
The official verdict is only the CodeCrafters tester output in `logs/`.

## License

No license chosen yet: all rights reserved by the owner. The challenge text belongs to CodeCrafters and is not reproduced here.
