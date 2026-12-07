#!/usr/bin/env python3
"""Win rate by opponent strength — is a result reasonable, given who we played?

Before this, every match row carried our trophy delta and nothing about the opponent, so a loss to a far
stronger player and a loss to a weaker one were indistinguishable. This report splits results by the gap
between their cups and ours, with Wilson intervals, and refuses to draw conclusions from small cells.

Usage:
    python tools/strength_report.py [--file runs/results.jsonl] [--anchor 660] [--last 100]

Without `--anchor`, our rating is unknown and only the raw opponent-cup distribution is shown.
"""
import argparse
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from autoplay.opp_tier import gap_bucket, our_rating  # noqa: E402


def wilson(w, n, z=1.96):
    """95% interval for a proportion. Reporting a bare 3/3 = 100% is how small samples lie."""
    if n == 0:
        return (0.0, 0.0)
    p = w / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - m) / d, (c + m) / d)


def load(path, last=None):
    rows = []
    with open(path) as f:
        for ln in f:
            ln = ln.strip()
            if ln:
                try:
                    rows.append(json.loads(ln))
                except json.JSONDecodeError:
                    continue
    return rows[-last:] if last else rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=os.path.join(ROOT, "runs", "results.jsonl"))
    ap.add_argument("--anchor", type=int, default=None, help="our cups before the first match in the window")
    ap.add_argument("--last", type=int, default=None)
    args = ap.parse_args()

    rows = load(args.file, args.last)
    have = [r for r in rows if r.get("opp_trophies")]
    print(f"rows: {len(rows)}  |  with opponent trophies: {len(have)}")
    if not have:
        print("\nNo opponent-trophy data yet. Collection starts with the next series "
              "(runner writes `opp_trophies` from the HUD a few seconds into each match).")
        return 0

    if args.anchor is None:
        vals = sorted(r["opp_trophies"] for r in have)
        med = vals[len(vals) // 2]
        print(f"\nopponent cups: median {med}  min {vals[0]}  max {vals[-1]}")
        print("Pass --anchor <our cups> to bucket by the gap and get win rates.")
        return 0

    # Walk back from the newest match and stop at the first unreadable delta: that suffix is the only stretch
    # where our rating is genuinely reconstructible. Older rows (booked from a banner, delta None) cannot be
    # re-anchored, and inventing a rating for them is exactly the failure this dataset is trying to avoid.
    run = []
    for r in reversed(have):
        d = r.get("trophy_delta")
        if d is None or (isinstance(d, str) and not d.strip().lstrip("+-").isdigit()):
            break
        run.append(r)
    run.reverse()
    if len(run) < len(have):
        print(f"  [note] {len(have) - len(run)} older row(s) have no readable delta; analysing the last {len(run)}")
    if not run:
        print("No contiguous run with readable deltas yet.")
        return 0

    ours, _broken = our_rating(args.anchor, [r.get("trophy_delta") for r in run])
    have = run

    buckets = {}
    for r, me in zip(have, ours):
        opp = r.get("opp_trophies")
        gap = None if me is None else opp - me
        b = gap_bucket(gap)
        w, n = buckets.get(b, (0, 0))
        buckets[b] = (w + (1 if r.get("verdict") == "win" else 0), n + 1)

    # Use the labels gap_bucket actually returns. Transforming ">=" into "≥" here silently dropped the two extreme
    # buckets from the table (83 of 120 rows in a synthetic check) because the dict key never matched.
    order = [gap_bucket(d) for d in (-900, -300, 0, 300, 900)]
    order.append("unknown")
    print(f"\n{'opponent vs us':22s} {'W-L':>7s} {'win%':>6s}   95% CI")
    print("-" * 58)
    for b in order:
        if b not in buckets:
            continue
        w, n = buckets[b]
        lo, hi = wilson(w, n)
        flag = "  (n<20: noise)" if n < 20 else ""
        print(f"{b:22s} {w:>3d}-{n - w:<3d} {100 * w / n:>5.0f}%  {100 * lo:>4.0f}-{100 * hi:<4.0f}{flag}")

    print("\nRead it this way: if the '≥500 below' cell is not clearly above 50%, the bot is losing to players it "
          "should beat — a strategy problem. If '≥500 above' is near 0%, those losses are expected and tell you "
          "nothing is broken.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
