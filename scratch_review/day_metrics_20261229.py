import glob, json, math, os, re, statistics, sys

DAY = sys.argv[1] if len(sys.argv) > 1 else "2026-12-29"
PREV = sys.argv[2] if len(sys.argv) > 2 else None
D = os.path.expanduser("~/.hermes/cra/daily")
VID = "/Users/jerryho/.hermes/cache/scratch/cra/runs/videos"

def wilson(w, n, z=1.96):
    if not n: return (0, 0)
    p = w / n; d = 1 + z * z / n; c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - m) / d, (c + m) / d)

def parse(day):
    files = sorted(glob.glob(f"{D}/{day}-ladder-run*.out"),
                   key=lambda p: int(re.search(r"run(\d+)", p).group(1)))
    rows = []
    for f in files:
        cur = None
        ver = None
        for line in open(f, errors="replace"):
            m = re.match(r"^strategy (v[\d.]+)", line)
            if m: ver = m.group(1)
            if line.startswith("=== match"):
                cur = {"run": os.path.basename(f), "ver": ver}
                rows.append(cur)
                continue
            if cur is None: continue
            m = re.search(r"RESULT:\s*(win|loss)\s*\(([^)]*)\)(.*)$", line)
            if m:
                flds = dict(re.findall(r"\b(deploys|defends|streak|attempts)=(\d+)", m.group(3)))
                t = re.search(r"trophy ([+-]?\d+)", m.group(2))
                cur.update(verdict=m.group(1),
                           delta=int(t.group(1)) if t else None,
                           deploys=int(flds.get("deploys", 0)),
                           defends=int(flds.get("defends", 0)),
                           streak=int(flds.get("streak", 0)))
                continue
            m = re.search(r"deploys/min:\s*([\d.]+)", line)
            if m: cur["dpm"] = float(m.group(1))
            if "towers_events" not in cur: cur["towers_events"] = []
            m = re.search(r"\[towers\] (LOST|TOOK) a tower at t=([\d.]+)s", line)
            if m:
                key = (m.group(1), m.group(2))
                if not cur["towers_events"] or cur["towers_events"][-1] != key:
                    cur["towers_events"].append(key)
            m = re.search(r"match over after (\d+)s", line)
            if m: cur["dur"] = int(m.group(1))
            m = re.search(r"recorded:\s*(.*)", line)
            if m: cur["clips"] = [c.strip() for c in m.group(1).split(",") if c.strip()]
            m = re.search(r"our trophies:\s*(\d+)", line)
            if m: cur["hdr_trophies"] = int(m.group(1))
    res = [r for r in rows if "verdict" in r]
    # header trophies = first run's
    return files, rows, res

def stats(day):
    files, rows, res = parse(day)
    n = len(res); w = sum(1 for r in res if r["verdict"] == "win")
    lo, hi = wilson(w, n)
    seq = "".join("W" if r["verdict"] == "win" else "L" for r in res)
    best = cur_ = 0
    for ch in seq:
        cur_ = cur_ + 1 if ch == "W" else 0
        best = max(best, cur_)
    dpm = [r["dpm"] for r in res if "dpm" in r]
    deploys = [r["deploys"] for r in res]
    defends = [r["defends"] for r in res]
    starved = sum(1 for d in deploys if d < 15)
    ttfl = []
    for r in res:
        for k, t in r.get("towers_events", []):
            if k == "LOST":
                ttfl.append(float(t)); break
    durs = [r["dur"] for r in res if "dur" in r]
    slow = [(r["run"], r.get("dur"), r["deploys"]) for r in res if r.get("dur") is not None and r["dur"] < 120]
    big = [(r["run"], r["deploys"], r.get("dur")) for r in res if r["deploys"] >= 40]
    clips = []
    for r in res:
        if r.get("dur") is not None and (r["dur"] < 120 or r["deploys"] >= 40):
            for c in r.get("clips", []):
                clips.append((r["run"], c, r.get("dur"), r["deploys"], bool(os.path.exists(os.path.join(VID, os.path.basename(c))))))
    hdr = [r.get("hdr_trophies") for r in rows if r.get("hdr_trophies") is not None]
    known = sum(r["delta"] for r in res if r.get("delta") is not None)
    unread = sum(1 for r in res if r.get("delta") is None)
    return {
        "day": day, "files": len(files), "matches": n, "wins": w, "losses": n - w,
        "wr": round(100 * w / n, 1), "ci95": [round(100 * lo, 1), round(100 * hi, 1)],
        "streak": best, "dpm_n": len(dpm),
        "dpm_median": round(statistics.median(dpm), 1) if dpm else None,
        "dpm_mean": round(statistics.mean(dpm), 1) if dpm else None,
        "dpm_below5": sum(1 for x in dpm if x < 5),
        "deploys_mean": round(statistics.mean(deploys), 1),
        "defends_mean": round(statistics.mean(defends), 1),
        "starved": starved,
        "ttfl_n": len(ttfl), "ttfl_median": round(statistics.median(ttfl), 1) if ttfl else None,
        "dur_median": round(statistics.median(durs), 1) if durs else None,
        "slow_under120": slow, "big_40plus": big, "clips": clips,
        "trophies_hdr": [hdr[0], hdr[-1]] if hdr else None,
        "delta_known": known, "delta_unread": unread,
        "by_run": [(r["run"], ) for r in []],
    }

def by_run(day):
    files, rows, res = parse(day)
    out = []
    for f in files:
        rr = [r for r in res if r["run"] == os.path.basename(f)]
        if not rr: continue
        n = len(rr); w = sum(1 for r in rr if r["verdict"] == "win")
        b = 0; c = 0
        for r in rr:
            c = c + 1 if r["verdict"] == "win" else 0; b = max(b, c)
        out.append((os.path.basename(f), n, w, n - w, round(100 * w / n, 1), b))
    return out

if __name__ == "__main__":
    print(json.dumps(stats(DAY)))
    for b in by_run(DAY): print("run:", b)
    if PREV:
        print(json.dumps(stats(PREV)))
        for b in by_run(PREV): print("prevrun:", b)
