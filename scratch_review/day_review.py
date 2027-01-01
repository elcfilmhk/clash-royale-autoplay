#!/usr/bin/env python3
"""Aggregate a day's ladder run logs into one day summary + extra review metrics."""
import glob
import json
import math
import os
import re
import statistics
import sys

sys.path.insert(0, "/Users/jerryho/.hermes/cache/scratch/cra/tools")
import block_summary as bs

DAILY = os.path.expanduser("~/.hermes/cra/daily")


def files_for(day):
    fs = glob.glob(os.path.join(DAILY, f"{day}-ladder-run*.out"))
    # chronological order (run numbers restart across chains and are not monotone in time)
    return sorted(fs, key=os.path.getmtime)


MATCH_RE = re.compile(r"^=== match (\d+)")
RESULT_RE = re.compile(r"RESULT:\s*(win|loss)\s*\(([^)]*)\)(.*)$")
TOWER_RE = re.compile(r"\[towers\]\s+(LOST|TOOK) a tower at t=([\d.]+)s \((ours|theirs) (\d+)->(\d+)\)")
TOWER_START_RE = re.compile(r"\[towers\] start ours=(\d+) theirs=(\d+)")
DPM_RE = re.compile(r"deploys/min:\s*([\d.]+)")
OVER_RE = re.compile(r"match over after (\d+)s")
REC_RE = re.compile(r"recorded:\s*(.+)")
TROPHIES_RE = re.compile(r"^\s*our trophies: (\S+)")
VERSION_RE = re.compile(r"^strategy (v[\d.]+)")


def analyse_day(day):
    fs = files_for(day)
    matches = []
    runs = []
    build = None
    version = None
    for p in fs:
        text = open(p, errors="replace").read()
        before = None
        cur = None
        run_results = []
        for line in text.splitlines():
            m = TROPHIES_RE.match(line)
            if m and before is None:
                before = m.group(1)
                build = build  # unknown
            v = VERSION_RE.match(line)
            if v and version is None:
                version = v.group(1)
            mm = MATCH_RE.match(line)
            if mm:
                if cur is not None:
                    matches.append(cur)
                cur = {"run": os.path.basename(p), "n": int(mm.group(1)), "towers": [],
                       "ours": None, "theirs": None, "dpm": None, "dur": None,
                       "recorded": None, "result": None, "trophy_delta": None,
                       "deploys": None, "defends": None, "streak": None}
                continue
            if cur is None:
                continue
            ts = TOWER_START_RE.search(line)
            if ts:
                cur["ours"], cur["theirs"] = int(ts.group(1)), int(ts.group(2))
                continue
            tw = TOWER_RE.search(line)
            if tw:
                kind, t, side, a, b = tw.group(1), float(tw.group(2)), tw.group(3), int(tw.group(4)), int(tw.group(5))
                cur["towers"].append((kind, t, side, a, b))
                continue
            rm = RESULT_RE.search(line)
            if rm:
                cur["result"] = rm.group(1)
                tm = bs.TROPHY_RE.search(rm.group(2))
                cur["trophy_delta"] = int(tm.group(1)) if tm else None
                fields = dict(bs.RESULT_FIELD_RE.findall(rm.group(3)))
                if "deploys" in fields:
                    cur["deploys"] = int(fields["deploys"])
                if "defends" in fields:
                    cur["defends"] = int(fields["defends"])
                if "streak" in fields:
                    cur["streak"] = int(fields["streak"])
                continue
            dp = DPM_RE.search(line)
            if dp:
                cur["dpm"] = float(dp.group(1))
                continue
            ov = OVER_RE.search(line)
            if ov:
                cur["dur"] = int(ov.group(1))
                continue
            rc = REC_RE.search(line)
            if rc:
                cur["recorded"] = rc.group(1).strip()
                continue
        if cur is not None:
            matches.append(cur)
        runs.append({"file": os.path.basename(p), "our_trophies": before,
                     "matches": sum(1 for x in matches if x["run"] == os.path.basename(p))})
    # keep only matches with a result for W-L
    results = [m for m in matches if m["result"] in ("win", "loss")]
    n = len(results)
    w = sum(1 for m in results if m["result"] == "win")
    seq = "".join("W" if m["result"] == "win" else "L" for m in results)
    best = cur_s = 0
    for ch in seq:
        cur_s = cur_s + 1 if ch == "W" else 0
        best = max(best, cur_s)
    lo, hi = bs.wilson(w, n)
    deploys = [m["deploys"] for m in results if m["deploys"] is not None]
    defends = [m["defends"] for m in results if m["defends"] is not None]
    dpm = [m["dpm"] for m in results if m["dpm"] is not None]
    durs = [m["dur"] for m in results if m["dur"] is not None]
    deltas = [m["trophy_delta"] for m in results if m["trophy_delta"] is not None]

    # towers: first LOST and first TOOK per match, debounced by state change
    lost_first, took_first, lost_events, took_events = [], [], 0, 0
    for m in results:
        ours = theirs = 2
        gl = gt = None
        for kind, t, side, a, b in m["towers"]:
            # debounce: only accept a transition that actually changes the stored state
            if side == "ours":
                if b >= ours:
                    continue
                ours = b
            else:
                if b >= theirs:
                    continue
                theirs = b
            if kind == "LOST":
                lost_events += 1
                if gl is None:
                    gl = t
            else:
                took_events += 1
                if gt is None:
                    gt = t
        if gl is not None:
            lost_first.append(gl)
        if gt is not None:
            took_first.append(gt)

    clips = [{"match": f"{m['run']}#{m['n']}", "deploys": m["deploys"], "dur": m["dur"],
              "dpm": m["dpm"], "result": m["result"], "clip": m["recorded"]}
             for m in results
             if (m["deploys"] or 0) >= 40 or (m["dur"] is not None and m["dur"] < 120)]

    before = runs[0]["our_trophies"] if runs else None
    after = None
    if before is not None and deltas:
        try:
            after = int(before) + sum(deltas)
        except ValueError:
            after = None

    return {
        "date": day, "files": len(fs), "strategy": version,
        "matches": n, "wins": w, "losses": n - w,
        "win_rate": round(100 * w / n, 1) if n else None,
        "ci95": [round(100 * lo, 1), round(100 * hi, 1)] if n else None,
        "longest_win_streak": best,
        "deploys_mean": round(statistics.mean(deploys), 1) if deploys else None,
        "defends_mean": round(statistics.mean(defends), 1) if defends else None,
        "defends_total": sum(defends),
        "deploys_per_min_mean": round(statistics.mean(dpm), 1) if dpm else None,
        "deploys_per_min_median": round(statistics.median(dpm), 1) if dpm else None,
        "dpm_lt5": sum(1 for d in dpm if d < 5),
        "dpm_n": len(dpm),
        "starved": sum(1 for d in deploys if d < 15),
        "deploys_lt15_n": len(deploys),
        "dumped": sum(1 for d in deploys if d > 40),
        "durations_median": statistics.median(durs) if durs else None,
        "dur_lt120": sum(1 for d in durs if d < 120),
        "dur_n": len(durs),
        "trophies_before": before, "trophies_after_derived": after,
        "trophy_delta_known": sum(deltas), "trophy_delta_unread": n - len(deltas),
        "tower_lost_events": lost_events, "tower_lost_matches": len(lost_first),
        "tower_lost_first_median": statistics.median(lost_first) if lost_first else None,
        "tower_took_events": took_events, "tower_took_matches": len(took_first),
        "tower_took_first_median": statistics.median(took_first) if took_first else None,
        "runs": runs, "seq": seq, "clips": clips,
    }


for d in sys.argv[1:]:
    print(json.dumps(analyse_day(d), ensure_ascii=False, indent=1))
