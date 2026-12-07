"""Turn the IL_Replay_1115 parquet dump into two compact tables we can analyse fast.

The raw dataset is 156k battle rows whose payload is a ~5 KB JSON blob each (decks, events, audit).
Parsing that on every question costs minutes, so this flattens it once into:

    battles.parquet  one row per battle: league, result, crowns, duration, both decks (card keys)
    plays.parquet    one row per play: replay_tag, side, card, x, y, t

Coordinates stay in RoyaleAPI raw units (x 0..18000, y 0..32000, y grows toward the OPPONENT's side).
"""
import glob
import json
import os
import sys

import pyarrow as pa
import pyarrow.parquet as pq

SRC = sys.argv[1] if len(sys.argv) > 1 else "/Volumes/Mac_extended2/cr-replays/IL_Replay_1115"
OUT = os.path.join(SRC, "extracted")

BATTLES_SCHEMA = pa.schema([
    ("replay_tag", pa.string()),
    ("league", pa.string()),
    ("result", pa.string()),
    ("team_crowns", pa.int8()),
    ("opp_crowns", pa.int8()),
    ("duration_s", pa.float32()),
    ("team_deck", pa.string()),
    ("opp_deck", pa.string()),
    ("n_plays", pa.int16()),
])
PLAYS_SCHEMA = pa.schema([
    ("replay_tag", pa.string()),
    ("side", pa.string()),
    ("card", pa.string()),
    ("x", pa.int16()),
    ("y", pa.int16()),
    ("t", pa.float32()),
    ("result", pa.string()),
    ("team_deck", pa.string()),
])


def main():
    os.makedirs(OUT, exist_ok=True)
    battles, plays = [], []
    files = sorted(glob.glob(os.path.join(SRC, "replays/part-*.parquet")))
    for fi, f in enumerate(files):
        tab = pq.read_table(f, columns=["replay_tag", "payload_json", "ranked_league",
                                        "team_crowns", "opponent_crowns", "result"])
        d = tab.to_pydict()
        for i in range(len(d["replay_tag"])):
            try:
                p = json.loads(d["payload_json"][i])
            except Exception:
                continue
            b = p.get("battle") or {}
            ev = p.get("events") or []
            try:
                tp = b["team"]["players"][0]
                op = b["opponent"]["players"][0]
            except Exception:
                continue
            tdeck = "|".join(c["card_key"] for c in tp.get("deck") or [])
            odeck = "|".join(c["card_key"] for c in op.get("deck") or [])
            dur = max((e.get("time_seconds") or 0) for e in ev) if ev else 0.0
            battles.append({
                "replay_tag": d["replay_tag"][i],
                "league": d["ranked_league"][i] or "",
                "result": d["result"][i] or "",
                "team_crowns": int(d["team_crowns"][i] or 0),
                "opp_crowns": int(d["opponent_crowns"][i] or 0),
                "duration_s": float(dur),
                "team_deck": tdeck,
                "opp_deck": odeck,
                "n_plays": sum(1 for e in ev if e.get("kind") == "play_card"),
            })
            for e in ev:
                if e.get("kind") != "play_card":
                    continue
                c = e.get("coordinates") or {}
                raw = c.get("raw_royaleapi_units") or {}
                if "x" not in raw:
                    continue
                plays.append({
                    "replay_tag": d["replay_tag"][i],
                    "side": e.get("side") or "",
                    "card": e.get("card_key") or "",
                    "x": int(raw["x"]),
                    "y": int(raw["y"]),
                    "t": float(e.get("time_seconds") or 0),
                    "result": d["result"][i] or "",
                    "team_deck": tdeck,
                })
        if (fi + 1) % 8 == 0:
            print(f"  {fi+1}/{len(files)} shards, {len(battles)} battles, {len(plays)} plays", flush=True)

    pq.write_table(pa.Table.from_pylist(battles, schema=BATTLES_SCHEMA), os.path.join(OUT, "battles.parquet"))
    pq.write_table(pa.Table.from_pylist(plays, schema=PLAYS_SCHEMA), os.path.join(OUT, "plays.parquet"))
    print(f"\nwrote {len(battles)} battles, {len(plays)} plays -> {OUT}")


if __name__ == "__main__":
    main()
