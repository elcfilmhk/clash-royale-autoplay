#!/bin/bash
# Weekly win-rate review for the Clash Royale bot: pull, run the simulator leaderboard, report the delta.
# Cron-friendly: no arguments, no device, no GPU. Writes to ~/projects/clash-royale-autoplay/simlab.
set -uo pipefail

REPO="${CRA_REPO:-$HOME/projects/clash-royale-autoplay}"
PY="${CRA_PY:-$HOME/projects/clash-royale-autoplay/.venv/bin/python}"
N="${CRA_N:-200}"
DELAY="${CRA_DELAY:-30}"        # ticks; 30 = 1.5 s, the real command delay

if [ ! -x "$PY" ]; then
  echo "leaderboard: python not found at $PY (set CRA_PY). The venv needs: pip install royalesim scikit-learn"
  exit 1
fi

if [ ! -d "$REPO" ]; then
  git clone -q https://github.com/elcfilmhk/clash-royale-autoplay.git "$REPO" || {
    echo "leaderboard: clone failed"; exit 1; }
fi
cd "$REPO" || exit 1
git pull -q --ff-only 2>/dev/null || echo "(pull skipped: local changes or offline; measuring the tree as it is)"
SHA=$(git rev-parse --short HEAD)

PREV_WIN=""
if [ -f simlab/leaderboard-history.jsonl ]; then
  PREV_WIN=$(tail -1 simlab/leaderboard-history.jsonl)
fi

echo "Clash Royale — weekly win-rate review"
echo "repo: $REPO @ $SHA"
SECONDS_DELAY=$(python3 -c "print(f\"{$DELAY/20:.1f}\")" 2>/dev/null || echo "?")
echo "config: N=$N per arm, command delay $DELAY ticks (${SECONDS_DELAY} s)"
echo

cd "$REPO/simlab" || exit 1
N_MATCHES="$N" DELAY="$DELAY" "$PY" leaderboard.py
rc=$?

echo
echo "--- real-human opponents (replay corpus) ---"
N_MATCHES="${CRA_REPLAY_N:-60}" DELAY="$DELAY" "$PY" replay_opponents.py 2>&1 | tail -8

echo
if [ -n "$PREV_WIN" ]; then
  echo "previous run (for comparison): $PREV_WIN"
  echo
  echo "review rule: a candidate is only interesting this week if its 95% interval is entirely above"
  echo "the previous version's point estimate. Anything inside the interval is noise — do not tune on it."
else
  echo "first run — no history yet; this becomes the baseline."
fi
exit $rc
