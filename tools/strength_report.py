#!/usr/bin/env python3
"""Win rate by opponent strength — is a result reasonable, given who we played?

Before this, every match row carried our trophy delta and nothing about the opponent, so a loss to a far
stronger player and a loss to a weaker one were indistinguishable. This report splits results by the gap
between their cups and ours, with Wilson intervals, and refuses to draw conclusions from small cells.

Usage:
    python tools/strength_report.py [--file runs/results.jsonl] [--anchor 660] [--last 100]

New rows carry our series-start lobby rating in `our_trophies`, so `--anchor` is only a fallback for rows whose
lobby read failed.
"""
import argparse
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from autoplay.opp_tier import CUP_MAX, CUP_MIN, gap_bucket  # noqa: E402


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


def resolve_our_ratings(rows, anchor=None):
    """Return one rating per row, using stored lobby reads before an explicit fallback anchor.

    Missing stored ratings stay unknown unless the caller supplied `--anchor`. That fallback is reported by the
    CLI; it is never silently applied and never inferred from opponent trophies.
    """
    ratings = []
    stored = fallback = unknown = 0
    for row in rows:
        value = row.get("our_trophies")
        if isinstance(value, bool) or not isinstance(value, int) or not CUP_MIN <= value <= CUP_MAX:
            value = None
        if value is not None:
            stored += 1
        elif anchor is not None:
            value = anchor
            fallback += 1
        else:
            unknown += 1
        ratings.append(value)
    return ratings, {"stored": stored, "fallback": fallback, "unknown": unknown}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=os.path.join(ROOT, "runs", "results.jsonl"))
    ap.add_argument("--anchor", type=int, default=None,
                    help="fallback cups when a row has no stored lobby rating")
    ap.add_argument("--last", type=int, default=None)
    args = ap.parse_args()

    rows = load(args.file, args.last)
    have = [r for r in rows if r.get("opp_trophies")]
    print(f"rows: {len(rows)}  |  with opponent trophies: {len(have)}")
    if not have:
        print("\nNo opponent-trophy data yet. Collection starts with the next series "
              "(runner writes `opp_trophies` from the HUD a few seconds into each match).")
        return 0

    ours, sources = resolve_our_ratings(have, args.anchor)
    if sources["stored"]:
        print(f"  our rating: stored lobby reading on {sources['stored']} row(s)")
    if sources["fallback"]:
        print(f"  [note] stored lobby rating unavailable for {sources['fallback']} row(s); "
              f"using --anchor {args.anchor}")
    if sources["unknown"]:
        print(f"  [note] no stored lobby rating and no --anchor for {sources['unknown']} row(s); "
              "those rows are bucketed as unknown")
    if not sources["stored"] and not args.anchor:
        vals = sorted(r["opp_trophies"] for r in have)
        med = vals[len(vals) // 2]
        print(f"\nopponent cups: median {med}  min {vals[0]}  max {vals[-1]}")
        print("No stored lobby rating is available. Pass --anchor <our cups> to bucket by the gap.")
        return 0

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
