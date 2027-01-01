#!/usr/bin/env python3
"""Review 2026-12-21 ladder day: aggregate the 25 short runs, compute metrics."""
import glob, json, math, os, re, statistics, subprocess, sys

DAY = sys.argv[1] if len(sys.argv) > 1 else "2026-12-21"
PREV = sys.argv[2] if len(sys.argv) > 2 else "2026-12-20"
D = os.path.expanduser("~/.hermes/cra/daily")
files = sorted(glob.glob(f"{D}/{DAY}-ladder-run*.out"), key=lambda p: (int(re.search(r"run(\d+)", p).group(1))))

rows = []       # per match dict
cur = None
ver_re = re.compile(r"^\s*strategy (v[\d.]+)")
for i, f in enumerate(files, 1):
    ver = None
    mt = None
    for line in open(f, errors="replace"):
        m = ver_re.match(line)
        if m: ver = m.group(1)
        if line.startswith("=== match"):
            mt = {"file": os.path.basename(f), "run": i, "version": ver}
            rows.append(mt)
            continue
        if mt is None: continue
        m = re.search(r"RESULT:\s*(win|loss)\s*\(([^)]*)\)(.*)$", line)
        if m:
            flds = dict(re.findall(r"\b(deploys|defends|streak|attempts)=(\d+)", m.group(3)))
            t = re.search(r"trophy ([+-]\d+)", m.group(2))
            mt.update(verdict=m.group(1), delta=int(t.group(1)) if t else None,
                      deploys=int(flds.get("deploys", 0)), defends=int(flds.get("defends", 0)),
                      streak=int(flds.get("streak", 0)), attempts=int(flds["attempts"]) if "attempts" in flds else None)
            continue
        m = re.search(r"deploys/min:\s*([\d.]+)", line)
        if m: mt["dpm"] = float(m.group(1))
        m = re.search(r"\[towers\] LOST a tower at t=([\d.]+)s", line)
        if m and "first_lost" not in mt: mt["first_lost"] = float(m.group(1))
        m = re.search(r"\[towers\] TOOK a tower at t=([\d.]+)s", line)
        if m and "first_took" not in mt: mt["first_took"] = float(m.group(1))
        m = re.search(r"match over after (\d+)s", line)
        if m: mt["dur"] = int(m.group(1))
        m = re.search(r"recorded: (.*)", line)
        if m: mt["clips"] = [c.strip() for c in m.group(1).split(",")]

res = [r for r in rows if "verdict" in r]
n = len(res); w = sum(1 for r in res if r["verdict"] == "win")

def wilson(w, n, z=1.96):
    if not n: return (0, 0)
    p = w / n; d = 1 + z*z/n; c = p + z*z/(2*n)
    m = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return ((c-m)/d, (c+m)/d)

lo, hi = wilson(w, n)
seq = "".join("W" if r["verdict"] == "win" else "L" for r in res)
best = cur_ = 0
for ch in seq:
    cur_ = cur_ + 1 if ch == "W" else 0
    best = max(best, cur_)

dpm = [r["dpm"] for r in res if "dpm" in r]
deploys = [r["deploys"] for r in res]
defends = [r["defends"] for r in res]
starved = sum(1 for r in res if r["verdict"] == "win" and r["deploys"] < 15)
starved_all = sum(1 for r in res if r["deploys"] < 15)
dumped = sum(1 for r in res if r["deploys"] > 40)
tl = [r["first_lost"] for r in res if "first_lost" in r]
durs = [r["dur"] for r in res if "dur" in r]
slow = [(r["file"], r.get("dur")) for r in res if r.get("dur") is not None and r["dur"] < 120]
big = [(r["file"], r["deploys"]) for r in res if r["deploys"] >= 40]
ver = {}
for r in res:
    d = ver.setdefault(r["version"], [0, 0])
    d[0] += 1; d[1] += r["verdict"] == "win"

print(json.dumps({
    "files": len(files), "matches": n, "wins": w, "losses": n - w,
    "wr": round(100*w/n, 1), "ci95": [round(100*lo, 1), round(100*hi, 1)],
    "longest_streak": best,
    "dpm_n": len(dpm), "dpm_median": round(statistics.median(dpm), 1),
    "dpm_mean": round(statistics.mean(dpm), 1),
    "deploys_mean": round(statistics.mean(deploys), 1),
    "defends_mean": round(statistics.mean(defends), 1),
    "starved_wins_lt15": starved, "starved_any_lt15": starved_all, "dumped_gt40": dumped,
    "first_lost_n": len(tl), "ttfl_median": round(statistics.median(tl), 1) if tl else None,
    "dur_n": len(durs), "dur_median": round(statistics.median(durs), 1) if durs else None,
    "slow_under_120": len(slow), "big_40plus": len(big),
    "by_version": {k: {"n": v[0], "w": v[1], "wr": round(100*v[1]/v[0], 1)} for k, v in sorted(ver.items())},
    "trophies_first_hdr": None,
}, indent=1))
