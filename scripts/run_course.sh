#!/usr/bin/env bash
# Run the remaining extensions in course order, one at a time, through scripts/run_extension.sh.
# For each step the independent command runs every harness of the extensions already done (regression)
# plus the current extension up to the current stage. Stops at the first extension that does not finish.
# Usage: scripts/run_course.sh [first-extension-name]
set -u
cd "$(dirname "$0")/.."
START=${1:-}
DONE="python3 tests/independent_stages.py {checkout} 7 && python3 tests/independent_lists.py {checkout} xj7"
started=${START:+no}
while IFS=$'\t' read -r name harness stages; do
  case "$name" in ''|\#*) continue;; esac
  if [ "${started:-yes}" = no ]; then
    if [ "$name" = "$START" ]; then started=yes; else DONE="$DONE && python3 tests/$harness.py {checkout}"; continue; fi
  fi
  mkdir -p "logs/$name"
  step="scripts/.step-$name.sh"
  cat > "$step" <<STEP
#!/usr/bin/env bash
cd "\$(dirname "\$0")/.."
exec python3 scripts/stage_runner.py --checkout "\${CC_CHECKOUT:-../codecrafters-redis-python}" \\
  --allow $stages \\
  --independent "$DONE && python3 tests/$harness.py {checkout} {slug}" \\
  --state logs/$name/runner-state.json --logs logs/$name "\$@"
STEP
  chmod +x "$step"
  echo "[$(date -u +%T)] === extension $name ($stages)"
  scripts/run_extension.sh "$step" "logs/$name" "$stages" || { echo "[$(date -u +%T)] STOP in extension $name"; exit 1; }
  DONE="$DONE && python3 tests/$harness.py {checkout}"
done < scripts/extensions.tsv
echo "[$(date -u +%T)] course finished"
