#!/usr/bin/env python3
"""Daily review numbers for 2026-12-30 (and 2026-12-29 comparison)."""
import json, math, re, glob, os, statistics

REPO = "/Users/jerryho/.hermes/cache/scratch/cra"
DAILY = os.path.expanduser("~/.hermes/cra/daily")

def wilson(w, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = w / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - m) / d), min(1.0, (c + m) / d))

def fisher_2x2(a, b, c, d):
    # two-sided Fisher exact p via hypergeometric sums
    n1, n2 = a + b, c + d
    k, n = a + c, n1 + n2
    def p_of(x):
        return math.comb(n1, x) * math.comb(n2, k - x) / math.comb(n, k)
    lo, hi = max(0, k - n2), min(k, n1)
    p0 = p_of(a)
    return sum(p_of(x) for x in range(lo, hi + 1) if p_of(x) <= p0 + 1e-12)

def streak(seq):
    best = cur = 0
    for c in seq:
        cur = cur + 1 if c == "W" else 0
        best = max(best, cur)
    return best

rows_all = []
with open(os.path.join(REPO, "runs/results.jsonl"), errors="replace") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        rows_all.append(r)

def day(rows, d):
    out = [r for r in rows if str(r.get("ts", ""))[:10] == d]
    out.sort(key=lambda r: str(r.get("ts")))
    return out

def stats(rows, label):
    n = len(rows)
    w = sum(1 for r in rows if r.get("verdict") == "win")
    seq = "".join("W" if r.get("verdict") == "win" else "L" for r in rows)
    lo, hi = wilson(w, n)
    dep = [r.get("deploys") or 0 for r in rows]
    dfn = [r.get("defends") or 0 for r in rows]
    dur = [r.get("duration_s") or 0 for r in rows]
    dpm = sorted(round((r.get("deploys") or 0) / (r.get("duration_s") or 1) * 60, 1) for r in rows)
    starved = sum(1 for d in dep if d < 15)
    starved8 = sum(1 for x in dpm if x < 5)
    tr = [r.get("our_trophies") for r in rows if isinstance(r.get("our_trophies"), (int, float))]
    td = [r.get("trophy_delta") for r in rows if isinstance(r.get("trophy_delta"), (int, float))]
    print(f"--- {label}: n={n} W={w} L={n-w} rate={100*w/n:.1f}% CI=[{100*lo:.1f},{100*hi:.1f}] streak={streak(seq)}")
    print(f"    deploys mean={statistics.mean(dep):.1f} med={statistics.median(dep):.0f} | defends mean={statistics.mean(dfn):.1f}")
    print(f"    deploys/min: mean={statistics.mean(dpm):.1f} median={statistics.median(dpm):.1f} min={dpm[0]} max={dpm[-1]} | under5={starved8}")
    print(f"    starved(deploys<15)={starved} | duration mean={statistics.mean(dur):.0f}s min={min(dur):.0f}s max={max(dur):.0f}s")
    print(f"    our_trophies: first={tr[0] if tr else None} last={tr[-1] if tr else None} n_known={len(tr)} | trophy_delta sum={sum(td) if td else None} n={len(td)}")
    print(f"    seq={seq}")
    return dict(n=n, w=w, l=n - w, lo=lo, hi=hi)

today = day(rows_all, "2026-12-30")
yest = day(rows_all, "2026-12-29")
st = stats(today, "2026-12-30 ALL")
sy = stats(yest, "2026-12-29 ALL")

# previous-day headline block (single run as summarised yesterday)
print("\n--- yesterday's reported block (2026-12-29.json): 30 matches, 17W-13L, 56.7% CI [39.2,72.6], streak 4")

p = fisher_2x2(st["w"], st["l"], sy["w"], sy["l"])
print(f"\nFisher today vs yesterday(all rows): p={p:.3f}")
prevjson = json.load(open(os.path.join(DAILY, "2026-12-29.json")))
p2 = fisher_2x2(st["w"], st["l"], prevjson["wins"], prevjson["losses"])
print(f"Fisher today vs yesterday's reported 30-match block: p={p2:.3f}")

# per-run breakdown today
runs = {}
for r in today:
    k = str(r.get("ts"))[:13]
    runs.setdefault(k, []).append(r)
print("\n--- today hourly buckets")
for k in sorted(runs):
    rr = runs[k]
    w = sum(1 for x in rr if x.get("verdict") == "win")
    print(f"  {k}: {len(rr)} matches, {w}W-{len(rr)-w}L")

# condition flags
print("\n--- condition flags today (deploys>=40 or duration<120s)")
for r in today:
    if (r.get("deploys") or 0) >= 40 or (r.get("duration_s") or 999) < 120:
        print("  ", r.get("ts"), r.get("verdict"), "deploys", r.get("deploys"), "dur", r.get("duration_s"), "videos", r.get("videos"))

print("\n--- last 10 results today:", "".join("W" if r.get("verdict") == "win" else "L" for r in today[-10:]))

# towers: debounced from logs
T_RE = re.compile(r"\[towers\] (LOST|TOOK) a tower at t=([\d.]+)s")
logs = sorted(glob.glob(os.path.join(DAILY, "2026-12-30-ladder-run*.out")))
print("\n--- tower events from logs:", len(logs), "logs")
first_lost = []
events = []
for lg in logs:
    inmatch = False
    seen = set()
    cur_first = None
    for line in open(lg, errors="replace"):
        if line.startswith("=== match"):
            if cur_first is not None:
                first_lost.append(cur_first)
            inmatch = True; seen = set(); cur_first = None
            continue
        m = T_RE.search(line)
        if m and inmatch:
            key = (m.group(1), m.group(2))
            if key in seen:
                continue  # debounce duplicate prints
            seen.add(key)
            events.append((m.group(1), float(m.group(2))))
            if m.group(1) == "LOST" and cur_first is None:
                cur_first = float(m.group(2))
    if cur_first is not None:
        first_lost.append(cur_first)

lost = [t for k, t in events if k == "LOST"]
took = [t for k, t in events if k == "TOOK"]
print(f"    LOST events={len(lost)} TOOK events={len(took)} matches_with_loss={len(first_lost)}")
if first_lost:
    print(f"    time-to-first-tower-lost: median={statistics.median(first_lost):.1f}s n={len(first_lost)} values={sorted(round(x,1) for x in first_lost)}")

# videos archive
print("\n--- recordings")
vd = os.path.expanduser("~/.hermes/cra/videos")
print("   ~/.hermes/cra/videos exists:", os.path.isdir(vd))
vdir = os.path.join(REPO, "runs/videos")
mp4 = sorted(glob.glob(os.path.join(vdir, "*.mp4")))
print(f"   runs/videos mp4 count={len(mp4)} total_MB={sum(os.path.getsize(p) for p in mp4)/1e6:.0f}")
today_vids = [v for r in today for v in (r.get("videos") or [])]
print(f"   today's referenced clips={len(today_vids)}")
