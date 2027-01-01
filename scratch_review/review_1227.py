#!/usr/bin/env python3
"""2026-12-27 ladder review: block metrics, towers, clips, vs 2026-12-26."""
import glob, math, os, re, statistics
from math import comb

D = os.path.expanduser("~/.hermes/cra/daily")
REPO = "/Users/jerryho/.hermes/cache/scratch/cra"


def wilson(w, n, z=1.96):
    if not n:
        return (0, 0)
    p = w / n; d = 1 + z * z / n; c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - m) / d, (c + m) / d)


def fisher(a, b, c, d):
    n = a + b + c + d
    p = lambda a_, b_, c_, d_: comb(a_ + b_, a_) * comb(c_ + d_, c_) / comb(n, a_ + c_)
    r1 = a + b; c1 = a + c
    p0 = p(a, b, c, d)
    tot = 0.0
    for x in range(max(0, c1 - (n - r1)), min(r1, c1) + 1):
        y = r1 - x; z = c1 - x; w = n - r1 - z
        pp = p(x, y, z, w)
        if pp <= p0 + 1e-12:
            tot += pp
    return tot


def load_day(day):
    files = sorted(glob.glob(f"{D}/{day}-ladder-run*.out"),
                   key=lambda p: int(re.search(r"run(\d+)", p).group(1)))
    out = []
    for f in files:
        ver = None
        tro_before = None
        rows = []; cur = None
        last_lost = None
        for line in open(f, errors="replace"):
            if ver is None:
                m = re.match(r"^strategy (v[\d.]+)", line)
                if m:
                    ver = m.group(1)
                m = re.search(r"our trophies: (\d+)", line)
                if m and tro_before is None:
                    tro_before = int(m.group(1))
            if line.startswith("=== match"):
                cur = {"clip": None, "dpm": None, "dur": None, "lost": [], "took": []}
                rows.append(cur); continue
            if cur is None:
                continue
            m = re.search(r"recorded: (.*)", line)
            if m:
                cur["clip"] = m.group(1).strip()
            m = re.search(r"deploys/min:\s*([\d.]+)", line)
            if m:
                cur["dpm"] = float(m.group(1))
            m = re.search(r"match over after (\d+)s", line)
            if m:
                cur["dur"] = int(m.group(1))
            m = re.search(r"\[towers\] LOST a tower at t=([\d.]+)s", line)
            if m:
                t = float(m.group(1))
                if not cur["lost"] or abs(cur["lost"][-1] - t) > 1.0:  # debounce
                    cur["lost"].append(t)
            m = re.search(r"\[towers\] TOOK a tower at t=([\d.]+)s", line)
            if m:
                t = float(m.group(1))
                if not cur["took"] or abs(cur["took"][-1] - t) > 1.0:
                    cur["took"].append(t)
            m = re.search(r"RESULT:\s*(win|loss)\s*\(([^)]*)\)(.*)$", line)
            if m:
                flds = dict(re.findall(r"\b(deploys|defends|streak|attempts)=(\d+)", m.group(3)))
                if "deploys" in flds:
                    cur.update(verdict=m.group(1), deploys=int(flds["deploys"]),
                               defends=int(flds.get("defends", 0)),
                               streak=int(flds.get("streak", 0)),
                               attempts=int(flds.get("attempts", 0)),
                               trophy=m.group(2))
        rows = [r for r in rows if "verdict" in r]
        out.append({"file": os.path.basename(f), "ver": ver, "before": tro_before, "rows": rows})
    return out


def summarize(run, label):
    rows = run["rows"]
    n = len(rows); w = sum(1 for r in rows if r["verdict"] == "win")
    seq = "".join("W" if r["verdict"] == "win" else "L" for r in rows)
    best = c = 0
    for ch in seq:
        c = c + 1 if ch == "W" else 0; best = max(best, c)
    lo, hi = wilson(w, n)
    dpm = [r["dpm"] for r in rows if r["dpm"] is not None]
    tl = [r["lost"][0] for r in rows if r["lost"]]
    tt = [r["took"][0] for r in rows if r["took"]]
    print(f"--- {label}: {run['file']} {run['ver']} n={n} {w}W-{n-w}L "
          f"{100*w/n:.1f}% [{100*lo:.1f},{100*hi:.1f}] streak={best}")
    print(f"    deploys/min med={statistics.median(dpm):.1f} min={min(dpm):.1f} "
          f"dpm<5={sum(1 for v in dpm if v<5)}")
    print(f"    deploys mean={statistics.mean(r['deploys'] for r in rows):.1f} "
          f"defends mean={statistics.mean(r['defends'] for r in rows):.1f} "
          f"starved(deploys<15)={sum(1 for r in rows if r['deploys']<15)}")
    print(f"    trophies before={run['before']} last_trophy_lines="
          f"{[r['trophy'] for r in rows[-3:]]}")
    if tl:
        print(f"    first-tower-lost events={len(tl)}/{n} median={statistics.median(tl):.1f}s "
              f"mean={statistics.mean(tl):.1f}s")
    else:
        print("    first-tower-lost events=0")
    if tt:
        print(f"    first-tower-took events={len(tt)}/{n} median={statistics.median(tt):.1f}s")
    clips = [(r["clip"], r["deploys"], r["dur"], r["verdict"]) for r in rows
             if r["deploys"] >= 40 or (r["dur"] is not None and r["dur"] < 120)]
    print(f"    flagged clips (>=40 deploys or <120s): {clips}")


def agg(rows):
    n = len(rows); w = sum(1 for r in rows if r["verdict"] == "win")
    return w, n


today = load_day("2026-12-27")
yest = load_day("2026-12-26")
print("=== TODAY runs")
for r in today:
    n = len(r["rows"]); w = sum(1 for x in r["rows"] if x["verdict"] == "win")
    dpm = [x["dpm"] for x in r["rows"] if x["dpm"] is not None]
    print(f"{r['file']} {r['ver']} {w}-{n-w} ({100*w/n:.1f}%) before={r['before']} "
          f"dpm_med={statistics.median(dpm) if dpm else None}")
print("=== YESTERDAY runs")
for r in yest:
    n = len(r["rows"]); w = sum(1 for x in r["rows"] if x["verdict"] == "win")
    print(f"{r['file']} {r['ver']} {w}-{n-w} ({100*w/n:.1f}%)")

complete_today = [r for r in today if len(r["rows"]) == 30]
print("complete today runs (30 matches):", len(complete_today),
      "in-progress:", [r["file"] for r in today if len(r["rows"]) != 30])

block = today[-2] if len(today[-1]["rows"]) < 30 else today[-1]
summarize(block, "TODAY BLOCK")

# no-videos check
vp = os.path.expanduser("~/.hermes/cra/videos")
print("videos dir exists:", os.path.isdir(vp), vp)
if os.path.isdir(vp):
    print("videos entries:", os.listdir(vp)[-5:])

# clips exist on disk?
rows = block["rows"]
for r in rows:
    if r["deploys"] >= 40 or (r["dur"] is not None and r["dur"] < 120):
        p = os.path.join(REPO, r["clip"]) if r["clip"] else None
        print("flagged clip exists:", r["clip"], bool(p and os.path.exists(p)), r["dur"], r["deploys"])

# yesterday block
yb = [r for r in yest if len(r["rows"]) == 30][-1]
summarize(yb, "YESTERDAY BLOCK")

# day-total comparisons (today = all runs recorded so far)
tr = [x for r in today for x in r["rows"]]
yr = [x for r in yest for x in r["rows"]]
tw, tn = agg(tr); yw, yn = agg(yr)
print(f"TODAY pooled runs1-{len(today)}: {tw}-{tn-tw} {100*tw/tn:.1f}% "
      f"[{100*wilson(tw,tn)[0]:.1f},{100*wilson(tw,tn)[1]:.1f}]")
print(f"YEST pooled: {yw}-{yn-yw} {100*yw/yn:.1f}% "
      f"[{100*wilson(yw,yn)[0]:.1f},{100*wilson(yw,yn)[1]:.1f}]")
print("Fisher today-pooled vs yest-pooled:", round(fisher(tw, tn-tw, yw, yn-yw), 3))
bw, bn = agg(block["rows"])
ywb, ynb = agg(yb["rows"])
print(f"Fisher today block vs yest block:", round(fisher(bw, bn-bw, ywb, ynb-ywb), 3))
print("Fisher today block vs today pooled:",
      round(fisher(bw, bn-bw, tw-bw, (tn-bn)-(tw-bw)), 3))

# same-arm (v7.28.0) pooled across both days
for day, runs in (("2026-12-27", today), ("2026-12-26", yest)):
    by = {}
    for r in runs:
        w0, n0 = agg(r["rows"])
        a = by.setdefault(r["ver"], [0, 0]); a[0] += w0; a[1] += n0
    print(day, {k: (v[0], v[1], round(100*v[0]/v[1], 1)) for k, v in by.items()})
v28 = [0, 0]
for runs in (today, yest):
    for r in runs:
        if r["ver"] == "v7.28.0":
            w0, n0 = agg(r["rows"]); v28[0] += w0; v28[1] += n0
print(f"v7.28.0 pooled 2 days: {v28[0]}-{v28[1]-v28[0]} {100*v28[0]/v28[1]:.1f}%")

# tower detection coverage, pooled all today's runs
alltl = [r["lost"][0] for r in tr if r["lost"]]
print(f"today all runs: first-tower-lost events={len(alltl)}/{len(tr)} "
      f"median={statistics.median(alltl) if alltl else None}")
alltl_y = [r["lost"][0] for r in yr if r["lost"]]
print(f"yest all runs: first-tower-lost events={len(alltl_y)}/{len(yr)} "
      f"median={statistics.median(alltl_y) if alltl_y else None}")
# duration stats for block
durs = [r["dur"] for r in rows if r["dur"] is not None]
print(f"block durations: n={len(durs)} min={min(durs) if durs else None} "
      f"median={statistics.median(durs) if durs else None}")
