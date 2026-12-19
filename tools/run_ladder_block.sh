#!/bin/sh
# One ladder block with the recording ON by default.
#
# CRA_RECORD=1 is what let the 2026-12-18 recording review prove the early-tower-collapse story from
# pixels (22 of 27 clips agreed with the log's own LOST event). It has been off since 2026-12-15:
# the last `recorded:` line in the daily logs is 2026-12-15-onegame.out. This wrapper turns it back
# on so every ladder block is reviewable offline afterwards.
#
# Usage:
#   tools/run_ladder_block.sh [VERSION] [DECK] [MAX_MATCHES]
#     VERSION      strategy version in autoplay.strategy.REGISTRY   (default 9.12)
#     DECK         deck combo in data/decks.json                   (default spear-giant)
#     MAX_MATCHES  matches in this block                            (default 10)
#
#   CRA_RECORD=0 tools/run_ladder_block.sh ...   # off for one run
#
# Writes ~/.hermes/cra/daily/<date>-ladder-run<N>.out (auto-numbered) and prints the log path.
set -eu

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${CRA_PY:-/opt/anaconda3/bin/python3}"
VERSION="${1:-9.12}"
DECK="${2:-spear-giant}"
MAX_MATCHES="${3:-10}"
OUTDIR="${CRA_DAILY:-$HOME/.hermes/cra/daily}"
DAY="$(date +%Y-%m-%d)"

mkdir -p "$OUTDIR"
N=1
while [ -e "$OUTDIR/$DAY-ladder-run$N.out" ]; do N=$((N + 1)); done
LOG="$OUTDIR/$DAY-ladder-run$N.out"

# CRA_RECORD defaults to 1 here; an explicit CRA_RECORD=0 in the caller's env wins.
REC="${CRA_RECORD:-1}"
cd "$ROOT"
# PYTHONPATH is exported by the Hermes host with a 3.14 site-packages that breaks this 3.13 venv.
CRA_RECORD="$REC" env -u PYTHONPATH "$PY" -u -m autoplay \
    --mode ladder --deck "$DECK" --version "$VERSION" \
    --matches 99 --max-matches "$MAX_MATCHES" --attended > "$LOG" 2>&1 &
echo "$LOG"
