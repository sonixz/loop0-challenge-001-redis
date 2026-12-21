# Contributing

This is a solo challenge log. Work happens in Loop0 loops (see [LOOP.md](LOOP.md)): one mission per loop,
reported in `loops/NNN-report.json`, accepted only by the owner.

- Branch: `main`; small commits, one per stage or per document change.
- Before pushing: run `python3 tests/independent_stages.py solution 7` and the secret grep in [CLAUDE.md](CLAUDE.md).
- Code is written in the private CodeCrafters checkout first, validated there with the official tester, then mirrored
  into `solution/`.
