# Backlog

1. Official Lists stages #TN7 → #XJ7: owner confirms the current stage in the web app, then one `scripts/lists_step.sh --submit` per stage; update the scorecard after each.
2. Secret scanning with gitleaks in a pre-commit hook or CI, alongside `scripts/privacy_check.sh`.
3. Return `-ERR` for missing or invalid arguments instead of closing the connection.
4. Clean up `BLPOP` waiters when their client disconnects.
5. Owner decision: next extension, or Benchmark 002.
