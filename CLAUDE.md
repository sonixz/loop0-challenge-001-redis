# CLAUDE.md

Way of working: see [LOOP.md](LOOP.md).

- Showcase repository only. The CodeCrafters submission checkout lives in the sibling folder
  `../codecrafters-redis-python` (its own Git remote; never re-clone, never overwrite, never copy its remote URL,
  `.git/` or starter README here — the README carries a private progress-banner id).
- Never commit the CodeCrafters repository path, tokens or keys. Before committing, run:
  `grep -rniE "git\.codecrafters\.io/[a-z0-9]|token|secret" --exclude-dir=.git .` and expect only documentation lines.
- Do not enable CodeCrafters "Publish to GitHub" toward this repository.
- Run: `cd solution && python3 -m app.main`. Test: `scripts/run_independent.sh`. Privacy: `scripts/privacy_check.sh`.
- No lint configured; standard library only, no dependencies.
- Official stage results come only from `codecrafters test` / `codecrafters submit` run in the checkout; save their
  output to `logs/` ANSI-stripped and redacted. Own tests are labelled "independent, not CodeCrafters-validated".
