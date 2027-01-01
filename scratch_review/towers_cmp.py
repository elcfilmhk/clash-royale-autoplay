import re, glob, os, statistics, sys

def load(pattern):
    paths = sorted(glob.glob(os.path.expanduser(pattern)))
    HDR = re.compile(r"^=== match (\d+)")
    TOWER = re.compile(r"\[towers\] (LOST|TOOK) a tower at t=([\d.]+)s")
    STRAT = re.compile(r"^\s*strategy (v[\d.]+)")
    out = []
    for p in paths:
        txt = open(p, errors='replace').read()
        m = STRAT.search(txt)
        ver = m.group(1) if m else None
        cur = None
        for line in txt.splitlines():
            h = HDR.match(line)
            if h:
                cur = {"ver": ver, "lost": [], "took": []}
                out.append(cur)
                continue
            if cur is None:
                continue
            t = TOWER.search(line)
            if t:
                cur["lost" if t.group(1) == "LOST" else "took"].append(float(t.group(2)))
    return out

for label, pat in [("2026-12-17", "~/.hermes/cra/daily/2026-12-17-ladder-run*.out"),
                   ("2026-12-18", "~/.hermes/cra/daily/2026-12-18-ladder-run*.out")]:
    ms = load(pat)
    firsts = sorted(m["lost"][0] for m in ms if m["lost"])
    print(label, "matches", len(ms), "with LOST", len(firsts), "median first-lost", statistics.median(firsts) if firsts else None,
          "p25/p75", statistics.quantiles(firsts, n=4)[0], statistics.quantiles(firsts, n=4)[2])
    for v in sorted({m["ver"] for m in ms}):
        sub = [m for m in ms if m["ver"] == v]
        f = sorted(m["lost"][0] for m in sub if m["lost"])
        print("   ", v, "n", len(sub), "with LOST", len(f), "median", statistics.median(f) if f else None,
              "took mean", round(statistics.mean(len(m["took"]) for m in sub), 2),
              "lost mean", round(statistics.mean(len(m["lost"]) for m in sub), 2),
              "matches with 0 took", sum(1 for m in sub if not m["took"]))
