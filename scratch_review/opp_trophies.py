#!/usr/bin/env python3
import json, statistics
P = "/Users/jerryho/.hermes/cache/scratch/cra/runs/results.jsonl"
for day in ("2026-12-20", "2026-12-21"):
    rows = []
    for line in open(P, errors="replace"):
        try: r = json.loads(line)
        except Exception: continue
        if str(r.get("ts", "")).startswith(day): rows.append(r)
    ot = [r["opp_trophies"] for r in rows if isinstance(r.get("opp_trophies"), int) and r["opp_trophies"] < 6000]
    ut = [r["our_trophies"] for r in rows if isinstance(r.get("our_trophies"), int) and r["our_trophies"] < 6000]
    w = sum(r["verdict"] == "win" for r in rows)
    print(day, "n", len(rows), "W", w, "wr", round(100*w/len(rows), 1),
          "| opp_troph median", statistics.median(ot) if ot else None,
          "range", (min(ot), max(ot)) if ot else None,
          "| our_troph median", statistics.median(ut) if ut else None)
