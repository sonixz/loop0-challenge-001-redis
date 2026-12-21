#!/usr/bin/env bash
# One checkpoint step of the Lists extension (Loop 003). Extra flags go to stage_runner.py,
# e.g. --submit. Needs the CodeCrafters CLI (CODECRAFTERS_CLI) and your own submission
# repository (CC_CHECKOUT, default ../codecrafters-redis-python).
set -u
cd "$(dirname "$0")/.."
exec python3 scripts/stage_runner.py \
  --checkout "${CC_CHECKOUT:-../codecrafters-redis-python}" \
  --allow mh6,tn7,lx4,sf6,ri1,gu5,fv6,ef1,jp1,ec3,xj7 \
  --independent "python3 tests/independent_stages.py {checkout} 7 && python3 tests/independent_lists.py {checkout} {slug}" \
  --state "${STATE:-logs/lists/runner-state.json}" \
  --logs "${LOGS:-logs/lists}" \
  "$@"
