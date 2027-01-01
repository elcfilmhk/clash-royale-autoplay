#!/usr/bin/env python3
"""Per-run block stats for 2026-12-26 including tower medians and Wilson."""
import glob, math, os, re, statistics

D = os.path.expanduser("~/.hermes/cra/daily")
files = sorted(glob.glob(f"{D}/2026-12-26-ladder-run*.out"),
               key=lambda p: int(re.search(r"run(\d+)", p).group(1)))


def wilson(w, n, z=1.96):
    if not n:
        return (0, 0)
    p = w / n; d = 1 + z * z / n; c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - m) / d, (c + m) / d)


rows_all = []
for f in files:
    ver = None; rows = []; cur = None
    for line in open(f, errors="replace"):
        m = re.match(r"^strategy (v[\d.]+)", line)
        if m and ver is None:
            ver = m.group(1)
        if line.startswith("=== match"):
            cur = {}; rows.append(cur); continue
        if cur is None:
            continue
        m = re.search(r"RESULT:\s*(win|loss)\s*\(([^)]*)\)(.*)$", line)
        if m:
            flds = dict(re.findall(r"\b(deploys|defends|streak|attempts)=(\d+)", m.group(3)))
            if "deploys" in flds:
                cur.update(verdict=m.group(1), deploys=int(flds["deploys"]),
                           defends=int(flds["defends"]), streak=int(flds["streak"]),
                           attempts=int(flds.get("attempts", 0)))
            continue
        m = re.search(r"deploys/min:\s*([\d.]+)", line)
        if m: cur["dpm"] = float(m.group(1))
        m = re.search(r"\[towers\] LOST a tower at t=([\d.]+)s", line)
        if m and "first_lost" not in cur: cur["first_lost"] = float(m.group(1))
        m = re.search(r"match over after (\d+)s", line)
        if m: cur["dur"] = int(m.group(1))
    rows = [r for r in rows if "verdict" in r]
    rows_all += rows
    n = len(rows); w = sum(1 for r in rows if r["verdict"] == "win")
    dpm = [r["dpm"] for r in rows if "dpm" in r]
    tl = [r["first_lost"] for r in rows if "first_lost" in r]
    seq = "".join("W" if r["verdict"] == "win" else "L" for r in rows)
    best = c = 0
    for ch in seq:
        c = c + 1 if ch == "W" else 0; best = max(best, c)
    wr = 100 * w / n
    lo, hi = wilson(w, n)
    print(f"{os.path.basename(f)} {ver} n={n} {w}W-{n-w}L {wr:.1f}% [{100*lo:.1f},{100*hi:.1f}] "
          f"streak={best} dpm_med={statistics.median(dpm):.1f} dpm_min={min(dpm):.1f} "
          f"deploys={statistics.mean(r['deploys'] for r in rows):.1f} defends={statistics.mean(r['defends'] for r in rows):.1f} "
          f"starved={sum(1 for r in rows if r['deploys']<15)} ttfl_n={len(tl)} ttfl_med={statistics.median(tl) if tl else None} "
          f"durs={len([r for r in rows if 'dur' in r])}")

n = len(rows_all); w = sum(1 for r in rows_all if r["verdict"] == "win")
print("DAY TOTAL", n, w, n - w, round(100 * w / n, 1), [round(100 * x, 1) for x in wilson(w, n)])
tl = [r["first_lost"] for r in rows_all if "first_lost" in r]
print("day ttfl n", len(tl), "median", statistics.median(tl))
