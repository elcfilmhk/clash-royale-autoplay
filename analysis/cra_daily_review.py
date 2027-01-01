#!/usr/bin/env python3
"""Daily review crunch for CRA ladder blocks (review cron helper).

Usage: python3 analysis/cra_daily_review.py <log> [<log> ...]
Prints per-block aggregates: W-L + Wilson CI, streaks, deploys/min, defends,
starved, trophies, time-to-first-tower-lost, notable matches (40+ deploys or
sub-120s), and the match record list for pooling.
"""
import re, sys, json, math, statistics

MATCH_RE = re.compile(r"^=== match (\d+)")
RESULT_RE = re.compile(r"^\s*RESULT:\s*(win|loss|draw)")
TROPHY_RE = re.compile(r"trophy\s+([+-]\d+|None)")
DEPLOY_RE = re.compile(r"deploys=(\d+)\s+defends=(\d+)\s+attempts=(\d+)")
STREAK_RE = re.compile(r"streak=(\d+)")
FIRST_LOST_RE = re.compile(r"\[towers\] LOST a tower at t=([\d.]+)s")
TOOK_RE = re.compile(r"\[towers\] TOOK a tower at t=([\d.]+)s")
OVER_RE = re.compile(r"match over after (\d+)s")
DPM_RE = re.compile(r"deploys/min:\s*([\d.]+)")
REC_RE = re.compile(r"recorded:\s*(\S+)")
STARVED_RE = re.compile(r"deploy\(\).*?(starv|giveup)")  # placeholder


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (100 * (c - h), 100 * (c + h))


def parse(path):
    matches = []
    cur = None
    for line in open(path, errors="replace"):
        if MATCH_RE.match(line):
            if cur:
                matches.append(cur)
            cur = {"idx": int(MATCH_RE.match(line).group(1)),
                   "first_lost": None, "took": None, "deploys": None,
                   "defends": None, "attempts": None, "result": None,
                   "trophy": None, "duration": None, "dpm": None,
                   "recorded": None, "starved": None, "towers_lost": 0}
            continue
        if cur is None:
            continue
        m = RESULT_RE.match(line)
        if m:
            cur["result"] = m.group(1)
            t = TROPHY_RE.search(line)
            cur["trophy"] = t.group(1) if t else None
            d = DEPLOY_RE.search(line)
            if d:
                cur["deploys"] = int(d.group(1))
                cur["defends"] = int(d.group(2))
                cur["attempts"] = int(d.group(3))
            continue
        m = FIRST_LOST_RE.search(line)
        if m:
            cur["towers_lost"] += 1
            if cur["first_lost"] is None:
                cur["first_lost"] = float(m.group(1))
        m = TOOK_RE.search(line)
        if m and cur["took"] is None:
            cur["took"] = float(m.group(1))
        m = OVER_RE.search(line)
        if m:
            cur["duration"] = int(m.group(1))
        m = DPM_RE.search(line)
        if m:
            cur["dpm"] = float(m.group(1))
        m = REC_RE.search(line)
        if m:
            cur["recorded"] = m.group(1)
    if cur:
        matches.append(cur)
    return matches


def summarize(path):
    ms = parse(path)
    res = [m for m in ms if m["result"] in ("win", "loss", "draw")]
    w = sum(1 for m in res if m["result"] == "win")
    l = sum(1 for m in res if m["result"] == "loss")
    # longest streak (by consecutive wins in the result order of *played* matches)
    seq = "".join("W" if m["result"] == "win" else ("L" if m["result"] == "loss" else "D") for m in res)
    best = cur_run = 0
    for ch in seq:
        if ch == "W":
            cur_run += 1
            best = max(best, cur_run)
        else:
            cur_run = 0
    dpms = [m["dpm"] for m in ms if m["dpm"] is not None]
    # recompute deploys/min from duration when dpm missing
    if not dpms:
        dpms = [60.0 * m["deploys"] / m["duration"] for m in ms
                if m["deploys"] and m["duration"]]
    dep = [m["deploys"] for m in res if m["deploys"] is not None]
    dfn = [m["defends"] for m in res if m["defends"] is not None]
    starved = sum(1 for m in res if m["deploys"] is not None and m["deploys"] < 15 and m["duration"])
    fl = [m["first_lost"] for m in res if m["first_lost"] is not None]
    notable = [m for m in res if (m["deploys"] or 0) >= 40 or (m["duration"] or 999) < 120]
    ci = wilson(w, w + l)
    return {
        "log": path, "matches": len(res), "w": w, "l": l,
        "win_rate": round(100 * w / max(1, w + l), 1), "ci95": [round(ci[0], 1), round(ci[1], 1)],
        "longest_streak": best, "seq": seq,
        "deploys_mean": round(statistics.mean(dep), 1) if dep else None,
        "defends_mean": round(statistics.mean(dfn), 1) if dfn else None,
        "dpm_mean": round(statistics.mean(dpms), 1) if dpms else None,
        "dpm_median": round(statistics.median(dpms), 1) if dpms else None,
        "dpm_min": round(min(dpms), 1) if dpms else None,
        "starved": starved,
        "first_lost_n": len(fl),
        "first_lost_median": round(statistics.median(fl), 1) if fl else None,
        "duration_median": round(statistics.median([m["duration"] for m in res if m["duration"]]), 0) if res else None,
        "trophies": [m["trophy"] for m in res],
        "notable": [(m["idx"], m["result"], m["deploys"], m["duration"], m["recorded"]) for m in notable],
        "records": [m["recorded"] for m in res],
        "raw": res,
    }


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    out = [summarize(p) for p in sys.argv[1:]]
    for s in out:
        s2 = {k: v for k, v in s.items() if k != "raw"}
        print(json.dumps(s2, ensure_ascii=False))
    # pooled
    if len(out) > 1:
        res = [m for s in out for m in s["raw"]]
        w = sum(1 for m in res if m["result"] == "win")
        l = sum(1 for m in res if m["result"] == "loss")
        ci = wilson(w, w + l)
        dpms = [m["dpm"] for m in res if m["dpm"] is not None]
        fl = sorted(m["first_lost"] for m in res if m["first_lost"] is not None)
        print(json.dumps({
            "POOLED": True, "matches": len(res), "w": w, "l": l,
            "win_rate": round(100 * w / max(1, w + l), 1), "ci95": [round(ci[0], 1), round(ci[1], 1)],
            "dpm_median": round(statistics.median(dpms), 1) if dpms else None,
            "first_lost_n": len(fl),
            "first_lost_median": round(statistics.median(fl), 1) if fl else None,
            "deploys_mean": round(statistics.mean([m["deploys"] for m in res if m["deploys"] is not None]), 1),
            "defends_mean": round(statistics.mean([m["defends"] for m in res if m["defends"] is not None]), 1),
            "starved": sum(1 for m in res if m["deploys"] is not None and m["duration"] and m["deploys"] < 15),
        }, ensure_ascii=False))


if __name__ == "__main__":
    main()
