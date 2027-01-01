import re, glob, os, statistics

paths = sorted(glob.glob(os.path.expanduser("~/.hermes/cra/daily/2026-12-18-ladder-run*.out")))
HDR = re.compile(r"^=== match (\d+)")
DUR = re.compile(r"match over after (\d+)s")
RESULT = re.compile(r"RESULT:\s*(win|loss)\s*\((.*?)\)\s*deploys=(\d+)\s*defends=(\d+)\s+attempts=(\d+)\s+streak=(\d+)")
TROPHY = re.compile(r"trophy ([+-]?\d+)")
TOWER = re.compile(r"\[towers\] (LOST|TOOK) a tower at t=([\d.]+)s")
STRAT = re.compile(r"^\s*strategy (v[\d.]+)")

allm = []
for p in paths:
    ver = None
    m = STRAT.search(open(p, errors='replace').read())
    if m:
        ver = m.group(1)
    cur = None
    for line in open(p, errors='replace'):
        h = HDR.match(line)
        if h:
            if cur:
                allm.append(cur)
            cur = {"file": os.path.basename(p), "ver": ver, "idx": int(h.group(1)), "lost": [], "took": []}
            continue
        if cur is None:
            continue
        d = DUR.search(line)
        if d:
            cur["dur"] = int(d.group(1))
        t = TOWER.search(line)
        if t:
            cur["lost" if t.group(1) == "LOST" else "took"].append(float(t.group(2)))
        r = RESULT.search(line)
        if r:
            tr = TROPHY.search(r.group(2))
            cur.update(verdict=r.group(1), delta=int(tr.group(1)) if tr else None,
                       deploys=int(r.group(3)), defends=int(r.group(4)), attempts=int(r.group(5)), streak=int(r.group(6)))
    if cur:
        allm.append(cur)

print("matches(header)", len(allm))
allm = [m for m in allm if "deploys" in m]
print("matches with RESULT", len(allm))
firsts = []
no_loss = 0
for mm in allm:
    lost = sorted(mm["lost"])
    dur = mm.get("dur")
    mm["rate"] = mm["deploys"] / (dur / 60.0) if dur else None
    mm["first_lost"] = lost[0] if lost else None
    if lost:
        firsts.append(lost[0])
    else:
        no_loss += 1
print("matches with LOST event:", len(firsts), "without:", no_loss)
print("median first-tower-lost t:", statistics.median(firsts))
print("sorted first lost:", sorted(firsts))
print("quartiles:", statistics.quantiles(firsts, n=4))
dups = sum(1 for mm in allm for a, b in zip(mm["lost"], mm["lost"][1:]) if b - a < 2.0)
print("LOST pairs within 2s (debounce candidates):", dups)

print("\nper-match: file idx ver dur deploys defends rate verdict first_lost lost# took#")
for mm in allm:
    rt = "%.1f" % mm["rate"] if mm["rate"] is not None else "NA"
    print("%s m%d %s dur=%s dep=%d def=%d rate=%s/min %s first_lost=%s lost=%d took=%d delta=%s" % (
        mm["file"], mm["idx"], mm["ver"], mm.get("dur"), mm["deploys"], mm["defends"], rt,
        mm["verdict"], mm["first_lost"], len(mm["lost"]), len(mm["took"]), mm["delta"]))

print("\n40+ deploys or <120s:")
for mm in allm:
    if mm["deploys"] >= 40 or (mm.get("dur") or 999) < 120:
        print(mm["file"], "match", mm["idx"], mm["verdict"], "deploys", mm["deploys"], "dur", mm.get("dur"))

print("\nunder 5 deploys/min:")
for mm in allm:
    if mm["rate"] is not None and mm["rate"] < 5.0:
        print(mm["file"], "match", mm["idx"], "%.1f/min" % mm["rate"], "deploys", mm["deploys"], "dur", mm.get("dur"))
print("rates sorted:", sorted(round(m["rate"], 1) for m in allm if m["rate"] is not None))
print("median rate:", statistics.median(m["rate"] for m in allm if m["rate"] is not None))
