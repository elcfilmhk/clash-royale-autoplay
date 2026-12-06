"""Convert our free-text match logs into the comparable match-record schema.

The logs are the raw trace (decisions, elixir, verification) but they are text, and every quantity in them is
in screen pixels. The elite dataset (IL_Replay_1115) is in 18x32 arena tiles. Without this conversion no
placement comparison between the two is honest, which is the whole point of keeping a record.

    python tools/log_to_match_records.py            # -> records/*.jsonl + records/records.parquet
"""
import glob
import json
import os
import re
import sys
from collections import defaultdict

import pyarrow as pa
import pyarrow.parquet as pq

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = os.path.join(REPO, "runs")
OUT = os.path.join(REPO, "records")

# Arena calibration for the 800x1340 tablet: the river's own edge sits at screen y=520 and our back wall at
# y=1200, so our half (16 tiles) is 42.5 px per tile. The field is 18 tiles wide across 800 px.
RIVER_Y, BACK_Y, LEFT_X, RIGHT_X = 520.0, 1200.0, 0.0, 800.0
TILE_PX_Y = (BACK_Y - RIVER_Y) / 16.0
TILE_PX_X = (RIGHT_X - LEFT_X) / 18.0


def to_tile(x, y):
    return (round((x - LEFT_X) / TILE_PX_X, 2), round((BACK_Y - y) / TILE_PX_Y, 2))


DECISION = re.compile(
    r"t=\s*([\d.]+)s\s+([A-Z][A-Z\- ]*?)\s+.*?->\s*([\w. ]+?)\s*\((\d+)\)\s*@\((\d+),\s*(\d+)\)"
    r"(?:\s*elixir_before=([\d.]+))?")
RESULT = re.compile(r"RESULT: (win|loss)\s+\(([^)]*)\)\s+deploys=(\d+) defends=(\d+) streak=(\d+)")
SUMMARY = re.compile(r"(win|loss)\s+deploys=(\d+)\s+defends=(\d+)\s+gold ours=(\d+) theirs=(\d+)")
MATCH_HDR = re.compile(r"=== match (\d+) \(strategy (v[\d.]+)\) ===")
DECKLINE = re.compile(r"deck [\w-]+: (.+)")
TELEM = re.compile(r"deploys/min: ([\d.]+)|elixir: generated (\d+), spent (\d+) \((\d+)%\).*leaked at cap (\d+) \((\d+)%\)|unaffordable=(\d+)")


def parse_log(path):
    """Yield one record dict per match block in a log file."""
    cur = None
    matches = []
    for line in open(path, errors="replace"):
        m = MATCH_HDR.search(line)
        if m:
            if cur:
                matches.append(cur)
            cur = {"idx": int(m.group(1)), "strategy": m.group(2), "events": [], "telemetry": {},
                   "deck": None, "result": None, "summary": None, "log": os.path.basename(path)}
            continue
        if cur is None:
            continue
        d = DECKLINE.search(line)
        if d and not cur["deck"]:
            cur["deck"] = [c.strip() for c in d.group(1).split("·")]
            continue
        dm = DECISION.search(line)
        if dm:
            t, mode, card, cost, x, y, e = dm.groups()
            xi, yi = int(x), int(y)
            # Guard: a few log lines carry a timestamp where a coordinate belongs (the regex is greedy across
            # wrapped lines). Anything outside the 800x1340 screen is not a placement - drop it rather than
            # writing a 35,154 px "deploy" into the record.
            if not (0 <= xi <= 800 and 0 <= yi <= 1340):
                continue
            tx, ty = to_tile(xi, yi)
            cur["events"].append({
                "t": float(t), "side": "ours", "kind": "play_card", "card": card.lower().replace(" ", "-"),
                "tile": {"x": tx, "y": ty}, "screen": {"x": xi, "y": yi},
                "elixir_before": float(e) if e else None, "mode": mode.strip(),
                "verified": "confirmed" if "[deploy]" not in line else "unverified",
            })
            continue
        for tm in TELEM.finditer(line):
            if tm.group(1):
                cur["telemetry"]["deploys_per_min"] = float(tm.group(1))
            elif tm.group(2):
                cur["telemetry"].update(elixir_generated=int(tm.group(2)), elixir_spent=int(tm.group(3)),
                                        spent_pct=int(tm.group(4)))
            elif tm.group(7):
                cur["telemetry"]["unaffordable"] = int(tm.group(7))
        rm = RESULT.search(line)
        if rm:
            cur["result"] = {"outcome": rm.group(1), "meta": rm.group(2),
                             "deploys": int(rm.group(3)), "defends": int(rm.group(4))}
            continue
        sm = SUMMARY.search(line)
        if sm:
            cur.setdefault("finals", []).append({"outcome": sm.group(1), "deploys": int(sm.group(2)),
                                                 "defends": int(sm.group(3)),
                                                 "crown_px_ours": int(sm.group(4)),
                                                 "crown_px_theirs": int(sm.group(5))})
    if cur:
        matches.append(cur)
    return matches


def main():
    os.makedirs(OUT, exist_ok=True)
    all_recs, rows = [], []
    for f in sorted(glob.glob(os.path.join(LOGS, "*.log"))):
        for m in parse_log(f):
            if not m["events"] and not m["result"]:
                continue
            mid = f"{os.path.basename(f).rsplit('.',1)[0]}-m{m['idx']}"
            rec = {
                "match_id": mid,
                "strategy": {"version": m["strategy"]},
                "deck": {"cards": m["deck"], "levels": None},
                "opponent": {"deck_observed": None, "deck_inferred": False},
                "result": {"outcome": (m["result"] or {}).get("outcome"),
                           "tower_hp": None,
                           "duration_s": max((e["t"] for e in m["events"]), default=None)},
                "events": m["events"],
                "telemetry": m["telemetry"],
                "artefacts": {"log": m["log"]},
                "_crowns": m.get("finals") or [],
            }
            all_recs.append(rec)
            for e in m["events"]:
                rows.append({
                    "match_id": mid, "strategy": m["strategy"], "outcome": (m["result"] or {}).get("outcome"),
                    "side": e["side"], "kind": e["kind"], "card": e["card"], "t": e["t"],
                    "tile_x": e["tile"]["x"], "tile_y": e["tile"]["y"],
                    "screen_x": e["screen"]["x"], "screen_y": e["screen"]["y"],
                    "mode": e["mode"], "elixir_before": e["elixir_before"],
                })

    with open(os.path.join(OUT, "matches.jsonl"), "w") as f:
        for r in all_recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    schema = pa.schema([("match_id", pa.string()), ("strategy", pa.string()), ("outcome", pa.string()),
                        ("side", pa.string()), ("kind", pa.string()), ("card", pa.string()),
                        ("t", pa.float32()), ("tile_x", pa.float32()), ("tile_y", pa.float32()),
                        ("screen_x", pa.int32()), ("screen_y", pa.int32()), ("mode", pa.string()),
                        ("elixir_before", pa.float32())])
    pq.write_table(pa.Table.from_pylist(rows, schema=schema), os.path.join(OUT, "events.parquet"))
    print(f"{len(all_recs)} matches, {len(rows)} events -> {OUT}")


if __name__ == "__main__":
    main()
