#!/usr/bin/env python3
"""Parse today's ladder logs into a review payload."""
import glob, json, math, os, re, statistics, sys

DAY = sys.argv[1] if len(sys.argv) > 1 else "2026-12-22"
DAILY = os.path.expanduser("~/.hermes/cra/daily")


def wilson(w, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = w / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - m) / d), min(1.0, (c + m) / d))


def natkey(p):
    m = re.search(r"run(\d+)\.out$", p)
    return int(m.group(1)) if m else 0


MATCH_RE = re.compile(r"^=+ match (\d+) \(strategy (v[\d.]+)", re.M)
RESULT_RE = re.compile(r"RESULT:\s*(win|loss).*?deploys=(\d+)\s+defends=(\d+).*?streak=(\d+)")
DUR_RE = re.compile(r"match over after (\d+)s")
DPM_RE = re.compile(r"deploys/min:\s*([\d.]+)")
TOWER_RE = re.compile(r"\[towers\]\s+(LOST|TOOK) a tower at t=([\d.]+)s")
VID_RE = re.compile(r"recorded:\s*(\S+)")
TROPHY_RE = re.compile(r"trophy ([+-]\d+)")
TOPHDR_RE = re.compile(r"^\s*our trophies:\s*(\S+)", re.M)
STRAT_RE = re.compile(r"^strategy (v[\d.]+) \((\S+)\)")


def parse(path):
    text = open(path, errors="replace").read()
    m0 = STRAT_RE.search(text)
    toph = TOPHDR_RE.search(text)
    run = {"file": os.path.basename(path), "strategy": m0.group(1) if m0 else None,
           "name": m0.group(2) if m0 else None,
           "trophies_hdr": toph.group(1) if toph else None, "matches": []}
    starts = [(m.start(), m.group(2)) for m in MATCH_RE.finditer(text)]
    for i, (pos, ver) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(text)
        blk = text[pos:end]
        r = RESULT_RE.search(blk)
        if not r:
            run["matches"].append({"verdict": None, "partial": True, "strategy": ver})
            continue
        dur = DUR_RE.search(blk)
        dpm = DPM_RE.search(blk)
        lost = [float(t) for k, t in TOWER_RE.findall(blk) if k == "LOST"]
        took = [float(t) for k, t in TOWER_RE.findall(blk) if k == "TOOK"]
        vid = VID_RE.search(blk)
        tr = TROPHY_RE.search(blk)
        run["matches"].append({
            "strategy": ver, "verdict": r.group(1), "deploys": int(r.group(2)),
            "defends": int(r.group(3)), "streak": int(r.group(4)),
            "dur": int(dur.group(1)) if dur else None,
            "dpm": float(dpm.group(1)) if dpm else None,
            "first_lost": lost[0] if lost else None, "lost": lost, "took": took,
            "video": vid.group(1) if vid else None,
            "trophy": int(tr.group(1)) if tr else None,
        })
    return run


files = sorted(glob.glob(f"{DAILY}/{DAY}-ladder-run*.out"), key=natkey)
out = []
for f in files:
    out.append(parse(f))

rows = [m for r in out for m in r["matches"] if m.get("verdict")]
n = len(rows)
w = sum(1 for m in rows if m["verdict"] == "win")
lo, hi = wilson(w, n)
seq = "".join("W" if m["verdict"] == "win" else "L" for m in rows)
best = cur = 0
for ch in seq:
    cur = cur + 1 if ch == "W" else 0
    best = max(best, cur)

# debounce: [towers] lines repeated within the same match count once
dur = [m["dur"] for m in rows if m["dur"]]
dpm = [m["dpm"] for m in rows if m["dpm"]]
deploys = [m["deploys"] for m in rows]
defends = [m["defends"] for m in rows]
lost_first = [m["first_lost"] for m in rows if m["first_lost"] is not None]

# per-strategy
per = {}
for m in rows:
    per.setdefault(m["strategy"], {"n": 0, "w": 0, "deploys": [], "lost": []})
    per[m["strategy"]]["n"] += 1
    per[m["strategy"]]["w"] += (m["verdict"] == "win")
    per[m["strategy"]]["deploys"].append(m["deploys"])
    if m["first_lost"] is not None:
        per[m["strategy"]]["lost"].append(m["first_lost"])

clips = [{"video": m["video"], "deploys": m["deploys"], "dur": m["dur"], "verdict": m["verdict"],
          "why": ("deploys>=40" if m["deploys"] >= 40 else "") + (" dur<120s" if m["dur"] and m["dur"] < 120 else "")}
         for m in rows if m["deploys"] >= 40 or (m["dur"] and m["dur"] < 120)]

summary = {
    "day": DAY, "logs": len(out), "runs": [{"file": r["file"], "strategy": r["strategy"], "name": r["name"],
                                            "trophies_hdr": r["trophies_hdr"], "matches": len(r["matches"])} for r in out],
    "matches": n, "wins": w, "losses": n - w, "win_rate": round(100 * w / n, 1) if n else None,
    "ci95": [round(100 * lo, 1), round(100 * hi, 1)] if n else None,
    "longest_streak": best, "seq": seq,
    "deploys_mean": round(statistics.mean(deploys), 1), "deploys_median": statistics.median(deploys),
    "deploys_per_min_mean": round(statistics.mean(dpm), 2) if dpm else None,
    "deploys_per_min_median": round(statistics.median(dpm), 2) if dpm else None,
    "dpm_below_5": sum(1 for x in dpm if x < 5), "dpm_n": len(dpm),
    "defends_mean": round(statistics.mean(defends), 1),
    "starved(<15)": sum(1 for x in deploys if x < 15), "dumped(>40)": sum(1 for x in deploys if x > 40),
    "dur_mean": round(statistics.mean(dur), 1) if dur else None,
    "dur_median": statistics.median(dur) if dur else None,
    "towers_lost_events": len(lost_first), "towers_lost_n": n,
    "median_first_lost": round(statistics.median(lost_first), 1) if lost_first else None,
    "took_events": sum(len(m["took"]) for m in rows),
    "trophies_hdr_first": out[0]["trophies_hdr"] if out else None,
    "trophies_hdr_last": out[-1]["trophies_hdr"] if out else None,
    "trophy_delta_known": sum(m["trophy"] for m in rows if m["trophy"] is not None),
    "trophy_unread": sum(1 for m in rows if m["trophy"] is None),
    "per_strategy": {k: {"n": v["n"], "w": v["w"], "wr": round(100 * v["w"] / v["n"], 1),
                         "deploys_mean": round(statistics.mean(v["deploys"]), 1),
                         "median_first_lost": round(statistics.median(v["lost"]), 1) if v["lost"] else None,
                         "lost_n": len(v["lost"])}
                     for k, v in sorted(per.items())},
    "clips": clips,
}
print(json.dumps(summary, ensure_ascii=False, indent=2))
