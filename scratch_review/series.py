#!/usr/bin/env python3
import json
P = "/Users/jerryho/.hermes/cache/scratch/cra/runs/results.jsonl"
for line in open(P, errors="replace"):
    try: r = json.loads(line)
    except Exception: continue
    if str(r.get("ts","")).startswith("2026-12-21"):
        print(r["ts"][11:19], r.get("strategy"), r["verdict"], "dep", r["deploys"], "def", r["defends"], "dur", r.get("duration_s"), "troph", r.get("our_trophies"), r.get("our_trophies_source"), "td", r.get("trophy_delta"), r.get("videos"))
