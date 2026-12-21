#!/usr/bin/env bash
# Take one extension through its stages: runner step (independent + official test + submit),
# then, only when the runner reports GATE, a guarded "Mark stage as complete" click in the
# browser window the owner signed in to (scripts/gate_click.js), then a CLI re-read.
# Stops at the first other outcome, at an unmoved stage, or after the last allowed slug.
# Usage: scripts/run_extension.sh <step-wrapper.sh> <logs-dir> <slug,slug,...>
# Needs CODECRAFTERS_CLI, node with playwright-core (PLAYWRIGHT_DIR), a browser on CDP 127.0.0.1:9333.
set -u
cd "$(dirname "$0")/.."
STEP=$1; LOGDIR=$2; ALLOW=$3
LAST=${ALLOW##*,}
CHECKOUT=${CC_CHECKOUT:-../codecrafters-redis-python}
cur() { (cd "$CHECKOUT" && "$CODECRAFTERS_CLI" task --raw 2>&1 | head -1 | sed -n 's/.*(#\([a-z0-9]*\)).*/\1/p'); }
for _ in $(seq 1 $(( $(tr ',' '\n' <<<"$ALLOW" | wc -l) + 2 ))); do
  s=$(cur)
  case ",$ALLOW," in *",$s,"*) ;; *) echo "[$(date -u +%T)] STOP: current #$s outside allow-list"; exit 0;; esac
  out=$("$STEP" --submit); echo "[$(date -u +%T)] $out"
  case "$out" in
    NEXT:*|SCOPE_END:*) [ "$s" = "$LAST" ] && exit 0; continue;;
    GATE:*) g=$(NODE_PATH="${PLAYWRIGHT_DIR:?}/node_modules" timeout 90 node scripts/gate_click.js "$s" "$ALLOW" "$PWD/$LOGDIR/gate-clicks.jsonl"); echo "[$(date -u +%T)] $g"
            case "$g" in CLICKED:*) ;; *) exit 2;; esac
            sleep 3; n=$(cur); echo "[$(date -u +%T)] CLI now #$n"
            [ "$n" = "$s" ] && { echo "STOP: stage did not move after the click"; exit 2; }
            [ "$s" = "$LAST" ] && exit 0;;
    *) exit 1;;
  esac
done
