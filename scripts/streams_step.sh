#!/usr/bin/env bash
# One checkpoint step of the Streams extension (Loop 004). Extra flags go to stage_runner.py,
# e.g. --submit. Needs the CodeCrafters CLI (CODECRAFTERS_CLI) and your own submission
# repository (CC_CHECKOUT, default ../codecrafters-redis-python).
set -u
cd "$(dirname "$0")/.."
exec python3 scripts/stage_runner.py \
  --checkout "${CC_CHECKOUT:-../codecrafters-redis-python}" \
  --allow cc3,cf6,hq8,yh3,xu6,zx1,yp1,fs1,um0,ru9,bs1,hw1,xu1 \
  --independent "python3 tests/independent_stages.py {checkout} 7 && python3 tests/independent_lists.py {checkout} xj7 && python3 tests/independent_streams.py {checkout} {slug}" \
  --state "${STATE:-logs/streams/runner-state.json}" \
  --logs "${LOGS:-logs/streams}" \
  "$@"
