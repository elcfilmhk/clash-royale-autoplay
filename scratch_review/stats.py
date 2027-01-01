import re, sys, math, statistics
sys.path.insert(0, "/Users/jerryho/.hermes/cache/scratch/cra/tools")
import block_summary as bs

def fisher(a, b, c, d):
    # two-sided Fisher exact (sum of tables as or more extreme)
    from math import comb
    n = a + b + c + d
    def p(a):
        return comb(a + b, a) * comb(c + d, c) / comb(n, a + c)
    lo = max(0, (a + c) - (c + d)); hi = min(a + b, a + c)
    obs = p(a)
    return sum(p(x) for x in range(lo, hi + 1) if p(x) <= obs + 1e-12)

print("Fisher 12-20 vs 12-19:", round(fisher(53, 45, 96, 98), 4))

# Mann-Whitney U for time-to-first-tower-lost, today vs yesterday, from the day_review module
sys.path.insert(0, "/Users/jerryho/.hermes/cache/scratch/cra/scratch_review")

def mwu(x, y):
    # normal approximation with tie correction, two-sided
    n1, n2 = len(x), len(y)
    allv = sorted(x + y)
    ranks = {}
    i = 0
    R = 0
    while i < len(allv):
        j = i
        while j + 1 < len(allv) and allv[j + 1] == allv[i]:
            j += 1
        r = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[allv[k]] = r
        i = j + 1
    r1 = sum(ranks[v] for v in x)
    u1 = r1 - n1 * (n1 + 1) / 2
    mu = n1 * n2 / 2
    sd = math.sqrt(n1 * n2 * (n1 + n2 + 1) / 12)
    z = (u1 - mu) / sd
    return z, z

# re-run day analysis inline
import json
D = "/Users/jerryho/.hermes/cra/daily/"
def firsts(day):
    out = []
    import glob, os
    fs = sorted(glob.glob(D + day + "-ladder-run*.out"), key=lambda p: int(re.search(r"run(\d+)\.out", p).group(1)))
    for p in fs:
        cur = None
        for line in open(p, errors="replace"):
            if re.match(r"^=== match", line):
                if cur is not None:
                    out.append(cur)
                cur = None
                continue
            m = re.search(r"\[towers\] (LOST|TOOK) a tower at t=([\d.]+)s \((ours|theirs) (\d+)->(\d+)\)", line)
            if m and cur is None and m.group(1) == "LOST":
                cur = float(m.group(2))
        if cur is not None:
            out.append(cur)
    return out

xt = firsts("2026-12-20")
xy = firsts("2026-12-19")
print("12-20 n=", len(xt), "median", statistics.median(xt))
print("12-19 n=", len(xy), "median", statistics.median(xy))
z, _ = mwu(xt, xy)
print("MWU z", round(z, 2), "approx two-sided p", round(2 * (1 - 0.5 * (1 + math.erf(abs(z) / math.sqrt(2)))), 4))

# run10 trophy deltas + all-run delta sums
for day in ("2026-12-20", "2026-12-19"):
    import glob
    fs = sorted(glob.glob(D + day + "-ladder-run*.out"), key=lambda p: int(re.search(r"run(\d+)\.out", p).group(1)))
    print(day, "runs", len(fs))
    for p in fs[-1:]:
        vals = []
        for line in open(p, errors="replace"):
            m = re.search(r"RESULT: (win|loss)\s*\(([^)]*)\)", line)
            if m:
                t = bs.TROPHY_RE.search(m.group(2))
                vals.append(int(t.group(1)) if t else None)
        known = [v for v in vals if v is not None]
        print(" ", p.split("/")[-1], "known", known, "sum", sum(known))
