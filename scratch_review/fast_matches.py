#!/usr/bin/env python3
import json, statistics
P = "/Users/jerryho/.hermes/cache/scratch/cra/runs/results.jsonl"
for day in ("2026-12-19", "2026-12-20", "2026-12-21"):
    rows = []
    for line in open(P, errors="replace"):
        try: r = json.loads(line)
        except Exception: continue
        if str(r.get("ts", "")).startswith(day) and r.get("duration_s") is not None: rows.append(r)
    fast = [r for r in rows if r["duration_s"] < 45 and r["deploys"] <= 10]
    slow = [r for r in rows if r not in fast]
    def wr(xs):
        return f"{sum(r['verdict']=='win' for r in xs)}/{len(xs)} ({100*sum(r['verdict']=='win' for r in xs)/len(xs):.1f}%)" if xs else "-"
    print(day, "n", len(rows), "all", wr(rows), "| fast<45s<=10dep:", len(fast), wr(fast), "| rest", len(slow), wr(slow))
# v9.12 before/after 07:00
for lo, hi in (("00:00", "07:00"), ("07:00", "24:00")):
    rows = []
    for line in open(P, errors="replace"):
        try: r = json.loads(line)
        except Exception: continue
        ts = str(r.get("ts", ""))
        if ts.startswith("2026-12-21") and lo <= ts[11:16] < hi and r.get("strategy") == "9.12.0": rows.append(r)
    print("v9.12", lo, hi, f"{sum(r['verdict']=='win' for r in rows)}/{len(rows)}", round(100*sum(r['verdict']=='win' for r in rows)/max(1,len(rows)),1))
