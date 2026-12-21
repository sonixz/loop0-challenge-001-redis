#!/usr/bin/env bash
# Reproducible runner for the INDEPENDENT stage checks (not CodeCrafters-validated).
# Runs tests/independent_stages.py (core stages 1-7), tests/independent_lists.py (Lists) and
# the harness of every extension in scripts/extensions.tsv against solution/ with every Python it finds
# (3.12 and 3.14 by default; override with PYTHONS="python3.13 /path/to/python").
# Usage: scripts/run_independent.sh [--save]   (--save writes logs/independent-py<version>.log)
set -u
cd "$(dirname "$0")/.."
save=0; [ "${1:-}" = "--save" ] && save=1
find_py() {  # $1 = version like 3.14
  command -v "python$1" 2>/dev/null && return
  command -v uv >/dev/null && uv python find "$1" 2>/dev/null
}
if [ -n "${PYTHONS:-}" ]; then read -r -a list <<< "$PYTHONS"; else
  list=(); for v in 3.12 3.14; do p=$(find_py "$v") && [ -n "$p" ] && list+=("$p"); done
fi
[ ${#list[@]} -eq 0 ] && list=(python3)
status=0
for py in "${list[@]}"; do
  ver=$("$py" -c 'import sys;print("%d.%d.%d"%sys.version_info[:3])')
  echo "== Python $ver ($py)"
  checks=("tests/independent_stages.py solution 7:core" "tests/independent_lists.py solution xj7:lists")
  while IFS=$'\t' read -r name harness stages; do
    [ -z "$name" ] || [ "${name#\#}" != "$name" ] && continue
    checks+=("tests/$harness.py solution ${stages##*,}:$name")
  done < scripts/extensions.tsv
  for t in "${checks[@]}"; do
    cmd=${t%%:*}; tag=${t##*:}
    if [ $save -eq 1 ]; then
      "$py" $cmd | tee "logs/independent-$tag-py$ver.log"; rc=${PIPESTATUS[0]}
    else
      "$py" $cmd; rc=$?
    fi
    [ $rc -ne 0 ] && status=1
  done
done
exit $status
