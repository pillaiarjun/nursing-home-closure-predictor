#!/bin/sh
# Full fallback fit in the background at low priority.
# Usage: hackathon/fallback/run_background.sh TAG [extra fit_models.py args, e.g. --no-gbm]
# Log: hackathon/fallback/out/TAG/run.log; its last line is DONE or FAILED.
set -u
[ $# -ge 1 ] || { echo "usage: $0 TAG [--no-gbm]" >&2; exit 2; }
TAG=$1; shift
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
OUT="$ROOT/hackathon/fallback/out/$TAG"
mkdir -p "$OUT"
LOG="$OUT/run.log"
nohup sh -c '
  echo "started $(date) tag='"$TAG"' args: $*"
  if nice -n 15 "'"$ROOT"'/.venv/bin/python" "'"$ROOT"'/hackathon/fallback/fit_models.py" --tag "'"$TAG"'" "$@"; then
    echo DONE
  else
    echo FAILED
  fi
' sh "$@" > "$LOG" 2>&1 &
echo "started pid $! -> $LOG"
echo "watch: tail -f $LOG"
