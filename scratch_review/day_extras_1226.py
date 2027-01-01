#!/usr/bin/env python3
"""2026-12-25/26 ladder review extras: Fisher tests, per-run lines, clip names, dpm floor."""
import glob, math, os, re

D = os.path.expanduser("~/.hermes/cra/daily")
VER_RE = re.compile(r"^strategy (v[\d.]+)")
REC_RE = re.compile(r"recorded: (.*)")
RES_RE = re.compile(r"RESULT:\s*(win|loss)\s*\(([^)]*)\)(.*)$")
FLD_RE = re.compile(r"\b(deploys|defends|streak|attempts)=(\d+)")
DPM_RE = re.compile(r"deploys/min:\s*([\d.]+)")
DUR_RE = re.compile(r"match over after (\d+)s")


def load(day):
    files = sorted(glob.glob(f"{D}/{day}-ladder-run*.out"),
                   key=lambda p: int(re.search(r"run(\d+)", p).group(1)))
    runs = []
    for f in files:
        run = {"file": os.path.basename(f), "ver": None, "rows": []}
        cur = None
        for line in open(f, errors="replace"):
            m = VER_RE.match(line)
            if m and run["ver"] is None:
                run["ver"] = m.group(1)
            if line.startswith("=== match"):
                cur = {"clip": None, "dpm": None, "dur": None}
                run["rows"].append(cur)
                continue
            if cur is None:
                continue
            m = REC_RE.search(line)
            if m:
                cur["clip"] = m.group(1).strip()
            m = DPM_RE.search(line)
            if m:
                cur["dpm"] = float(m.group(1))
            m = DUR_RE.search(line)
            if m:
                cur["dur"] = int(m.group(1))
            m = RES_RE.search(line)
            if m:
                flds = dict(FLD_RE.findall(m.group(3)))
                if "deploys" in flds and "defends" in flds:
                    cur.update(verdict=m.group(1), deploys=int(flds["deploys"]),
                               defends=int(flds["defends"]), attempts=int(flds.get("attempts", 0)))
        run["rows"] = [r for r in run["rows"] if "verdict" in r]
        runs.append(run)
    return runs


def fisher(a, b, c, d):
    """two-sided Fisher exact p for [[a,b],[c,d]]"""
    from math import comb
    n = a + b + c + d
    def p(a_, b_, c_, d_):
        return comb(a_ + b_, a_) * comb(c_ + d_, c_) / comb(n, a_ + c_)
    lo = max(0, a + b - (c + d)) - 0
    # sum over all tables with same margins as or more extreme
    r1 = a + b; c1 = a + c
    p0 = p(a, b, c, d)
    tot = 0.0
    for x in range(max(0, c1 - (n - r1)), min(r1, c1) + 1):
        y = r1 - x; z = c1 - x; w = n - r1 - z
        pp = p(x, y, z, w)
        if pp <= p0 + 1e-12:
            tot += pp
    return tot


def wilson(w, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = w / n; d = 1 + z * z / n; c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - m) / d, (c + m) / d)


for day in ("2026-12-25", "2026-12-26"):
    runs = load(day)
    print(f"\n=== {day}: {len(runs)} runs, {sum(len(r['rows']) for r in runs)} matches")
    for r in runs:
        rows = r["rows"]
        w = sum(1 for x in rows if x["verdict"] == "win")
        dpm = [x["dpm"] for x in rows if x["dpm"] is not None]
        print(f"  {r['file']} {r['ver']} {w}W-{len(rows)-w}L "
              f"({100*w/len(rows):.1f}%) dpm_min={min(dpm):.1f} dpm_med={sorted(dpm)[len(dpm)//2]:.1f}")

all_rows = {d: [x for r in load(d) for x in r["rows"]] for d in ("2026-12-25", "2026-12-26")}
for d, rows in all_rows.items():
    dpm = [x["dpm"] for x in rows if x["dpm"] is not None]
    durs = [x["dur"] for x in rows if x["dur"] is not None]
    print(f"{d}: dpm n={len(dpm)} min={min(dpm)} max={max(dpm)} <5={sum(1 for v in dpm if v<5)} "
          f"<7={sum(1 for v in dpm if v<7)}; dur n={len(durs)} min={min(durs)}")

# pooled arm records
for d in ("2026-12-25", "2026-12-26"):
    runs = load(d)
    arm = {}
    for r in runs:
        w = sum(1 for x in r["rows"] if x["verdict"] == "win")
        a = arm.setdefault(r["ver"], [0, 0])
        a[0] += len(r["rows"]); a[1] += w
    print(d, {k: (v[1], v[0], round(100 * v[1] / v[0], 1)) for k, v in arm.items()})

# today pooled per arm across both days
agg = {}
for d in ("2026-12-25", "2026-12-26"):
    for r in load(d):
        w = sum(1 for x in r["rows"] if x["verdict"] == "win")
        a = agg.setdefault(r["ver"], [0, 0])
        a[0] += len(r["rows"]); a[1] += w
print("pooled 2 days", {k: (v[1], v[0], round(100 * v[1] / v[0], 1)) for k, v in agg.items()})
v28 = agg["v7.28.0"]; v29 = agg["v7.29.0"]; v23 = agg["v7.23.0"]
print("fisher v28 vs v29:", round(fisher(v28[1], v28[0] - v28[1], v29[1], v29[0] - v29[1]), 3))
print("fisher v28 vs v23:", round(fisher(v28[1], v28[0] - v28[1], v23[1], v23[0] - v23[1]), 3))
print("fisher v29 vs v23:", round(fisher(v29[1], v29[0] - v29[1], v23[1], v23[0] - v23[1]), 3))

today = all_rows["2026-12-26"]; yest = all_rows["2026-12-25"]
tw = sum(1 for x in today if x["verdict"] == "win"); yw = sum(1 for x in yest if x["verdict"] == "win")
print("today vs yest fisher:", round(fisher(tw, len(today) - tw, yw, len(yest) - yw), 3))
print("today wilson:", [round(100 * v, 1) for v in wilson(tw, len(today))])
print("yest wilson:", [round(100 * v, 1) for v in wilson(yw, len(yest))])

# clips flagged today
big = [(x["clip"], x["deploys"], x["dur"], x["verdict"]) for x in today if x["deploys"] >= 40]
fast = [(x["clip"], x["deploys"], x["dur"], x["verdict"]) for x in today if x["dur"] is not None and x["dur"] < 120]
print("today 40+:", big)
print("today <120s:", len(fast))
for x in sorted(fast, key=lambda t: t[2])[:8]:
    print("  ", x)
# are clips on disk?
import glob as g
for c in [b[0] for b in big] + [f[0] for f in fast[:8]]:
    print("exists", c, bool(c and g.glob(f"/Users/jerryho/.hermes/cache/scratch/cra/runs/videos/{os.path.basename(c)}")))
