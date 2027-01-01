#!/usr/bin/env python3
"""Day metrics from runs/results.jsonl (structured) for the daily review."""
import json, math, statistics, sys
from collections import Counter, defaultdict

P = "/Users/jerryho/.hermes/cache/scratch/cra/runs/results.jsonl"
day = sys.argv[1]
rows = []
for line in open(P, errors="replace"):
    try: r = json.loads(line)
    except Exception: continue
    if str(r.get("ts", "")).startswith(day): rows.append(r)

def wilson(w, n, z=1.96):
    if not n: return (0, 0)
    p = w/n; d = 1+z*z/n; c = p+z*z/(2*n)
    m = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return ((c-m)/d, (c+m)/d)

n = len(rows); w = sum(r["verdict"] == "win" for r in rows)
lo, hi = wilson(w, n)
seq = "".join("W" if r["verdict"] == "win" else "L" for r in rows)
best = cur = 0
for c in seq:
    cur = cur+1 if c == "W" else 0; best = max(best, cur)
durs = [r["duration_s"] for r in rows if r.get("duration_s") is not None]
dpm = [r["deploys"] / r["duration_s"] * 60 for r in rows if r.get("duration_s")]
byv = defaultdict(lambda: [0, 0])
for r in rows:
    byv[r.get("strategy")][0] += 1
    byv[r.get("strategy")][1] += r["verdict"] == "win"
short = [(r["ts"], r.get("duration_s"), r["verdict"], r.get("strategy"), r.get("videos")) for r in rows if r.get("duration_s") is not None and r["duration_s"] < 120]
big = [(r["ts"], r["deploys"], r.get("videos")) for r in rows if r.get("deploys", 0) >= 40]
tr = [r.get("our_trophies") for r in rows if r.get("our_trophies") is not None]
print(json.dumps({
 "n": n, "w": w, "l": n-w, "wr": round(100*w/n,1), "ci95": [round(100*lo,1), round(100*hi,1)],
 "streak": best,
 "deploys_mean": round(statistics.mean([r["deploys"] for r in rows]),1),
 "attempts_mean": round(statistics.mean([r["deploy_attempts"] for r in rows if r.get("deploy_attempts") is not None]),1) if any(r.get("deploy_attempts") is not None for r in rows) else None,
 "defends_mean": round(statistics.mean([r["defends"] for r in rows]),1),
 "dpm_median": round(statistics.median(dpm),1) if dpm else None,
 "dpm_mean": round(statistics.mean(dpm),1) if dpm else None,
 "dpm_under5": sum(1 for x in dpm if x < 5),
 "low_deploy_lt15": sum(1 for r in rows if r["deploys"] < 15),
 "low_deploy_lt15_wins": sum(1 for r in rows if r["deploys"] < 15 and r["verdict"]=="win"),
 "dur_median": round(statistics.median(durs),1) if durs else None,
 "dur_n": len(durs),
 "under120_n": len(short), "ge40_n": len(big),
 "by_strategy": {k: {"n": v[0], "w": v[1], "wr": round(100*v[1]/v[0],1)} for k, v in sorted(byv.items())},
 "tro  ours_first": tr[0] if tr else None, "trophies_last": tr[-1] if tr else None,
 "trophies_seen": sorted(set(tr)) if tr else [],
 "trophy_delta_sum": sum(r["trophy_delta"] for r in rows if isinstance(r.get("trophy_delta"), int)),
 "trophy_delta_null": sum(1 for r in rows if r.get("trophy_delta") is None),
 "sample_short": short[:6], "sample_big": big[:5],
}, ensure_ascii=False, indent=1))
