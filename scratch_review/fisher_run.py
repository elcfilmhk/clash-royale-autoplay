#!/usr/bin/env python3
"""Fisher exact + Wilson for the 2026-12-25 ladder review comparisons."""
import math
import sys

sys.path.insert(0, "/Users/jerryho/.hermes/cache/scratch/cra/tools")
try:
    from scipy.stats import fisher_exact
except Exception:
    fisher_exact = None


def lchoose(n, k):
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def fisher(a, b, c, d):
    """Two-sided Fisher exact, table [[a,b],[c,d]]."""
    if fisher_exact:
        return float(fisher_exact([[a, b], [c, d]], alternative="two-sided")[1])
    n = a + b + c + d
    r1 = a + b
    obs = lchoose(a + c, a) + lchoose(b + d, b) - lchoose(n, r1)
    lo, hi = max(0, r1 - (b + d)), min(a + c, r1)
    tot = 0.0
    for k in range(lo, hi + 1):
        lp = lchoose(a + c, k) + lchoose(b + d, r1 - k) - lchoose(n, r1)
        if lp <= obs + 1e-9:
            tot += math.exp(lp)
    return min(1.0, tot)


def wilson(w, n, z=1.96):
    p = w / n
    dd = 1 + z * z / n
    c = (p + z * z / (2 * n)) / dd
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / dd
    return 100 * (c - h), 100 * (c + h)


if __name__ == "__main__":
    print("scipy fisher:", bool(fisher_exact))
    tests = [
        ("run6 9/30 vs run5 13/27 (same build, previous block)", (9, 21, 13, 14)),
        ("run6 9/30 vs yesterday v7.28 pool 32/85", (9, 21, 32, 53)),
        ("today v7.28 pool 67/147 vs yesterday v7.28 pool 32/85", (67, 80, 32, 53)),
        ("today all 83/185 vs yesterday all 163/237", (83, 102, 163, 237)),
        ("v7.28 2-block pool 99/232 vs v7.23 base 151/365", (99, 133, 151, 214)),
        ("v7.28 2-block pool 99/232 vs 45% arms baseline (0.45)", (99, 133, 45, 55)),
        ("today v7.28 pool 67/147 vs 12-23 v7.23 119/279", (67, 80, 119, 160)),
    ]
    for label, (a, b, c, d) in tests:
        print("%-55s p=%.3f  r1=%.1f%% r2=%.1f%%" %
              (label, fisher(a, b, c, d), 100 * a / (a + b), 100 * c / (c + d)))
        if label.startswith("v7.28 2-block pool") or label.startswith("today v7.28 pool"):
            print("    wilson first arm:", [round(x, 1) for x in wilson(a, a + b)])
            print("    wilson second arm:", [round(x, 1) for x in wilson(c, c + d)])
