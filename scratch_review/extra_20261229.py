import math, json, re, glob, os, sys
sys.path.insert(0, "/Users/jerryho/.hermes/cache/scratch/cra/scratch_review")
import day_metrics_20261229 as dm

files, rows, res = dm.parse("2026-12-29")
short = [r for r in res if r.get("dur") is not None and r["dur"] < 120]
big = [r for r in res if r["deploys"] >= 40]
print("short n=", len(short), "W", sum(1 for r in short if r["verdict"] == "win"), "L", sum(1 for r in short if r["verdict"] == "loss"))
print("big:", [(r["run"], r["deploys"], r.get("dur"), r["verdict"], r.get("clips")) for r in big])
print("short clips existing:", sorted({os.path.basename(c) for r in short for c in r.get("clips", []) if os.path.exists(dm.VID + "/" + os.path.basename(c))}))
allclips = sorted({os.path.basename(c) for r in res for c in r.get("clips", [])})
exist = [c for c in allclips if os.path.exists(dm.VID + "/" + c)]
print("clips recorded", len(allclips), "existing", len(exist), exist)

def fisher(a, b, c, d):
    from scipy.stats import fisher_exact
    return fisher_exact([[a, b], [c, d]])[1]


print("fisher today vs yday run7:", round(fisher(89, 88, 18, 12), 3))
print("fisher vs 41.2%: ", round(fisher(89, 88, 412, 588), 3))
print("fisher run6 vs yday run7:", round(fisher(17, 13, 18, 12), 3))
print("fisher today first half vs second half:", round(fisher(45, 43, 44, 45), 3))
