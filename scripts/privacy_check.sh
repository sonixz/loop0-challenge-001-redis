#!/usr/bin/env bash
# Fails if the working tree contains a private CodeCrafters repository path, a CodeCrafters
# progress-banner URL, an agent session URL or a common token shape. Patterns are generic:
# the private values themselves are never written into this repository.
cd "$(dirname "$0")/.."
patterns='git\.codecrafters\.io/[A-Za-z0-9]{6,}|backend\.codecrafters\.io/progress|claude\.ai/code/session_|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY'
if git ls-files -co --exclude-standard | grep -v '^scripts/privacy_check.sh$' | xargs grep -nIE "$patterns" 2>/dev/null; then
  echo "privacy_check: FAILED (matches above)"; exit 1
fi
echo "privacy_check: OK ($(git ls-files -co --exclude-standard | wc -l) files scanned)"
