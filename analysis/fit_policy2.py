"""What actually separates winners from losers? (no elixir data needed)

The rate fit showed wins and losses play at the same tempo (8.33 vs 8.23 plays/min, 4.0 s median gap), so
"how many cards" is not the discriminator. This measures the four candidates that remain:

  1. combo_rate   — of all tank plays, how many get a second card within 5 s (a real push)
  2. alone_rate   — share of plays with no team card within +-3 s (a card walking alone)
  3. forward_share— share of plays placed past the river (y < 16) vs in our half
  4. defence lag  — median seconds from an opponent play to our next play
"""
import collections
import glob
import json
import statistics

ROOT = "/Volumes/Mac_extended2/cr-replays/IL_Replay_1115"
TANKS = {"giant", "golem", "lava-hound", "pekka", "mega-knight", "electro-giant", "goblin-giant",
         "royal-giant", "skeleton-king", "elixir-golem", "giant-skeleton", "hog-rider", "battle-ram",
         "balloon", "miner", "goblin-drill", "wall-breakers", "ram-rider"}
RIVER = 16.0


def main():
    import pandas as pd

    agg = {k: collections.Counter() for k in ("win", "loss")}
    lags = {"win": [], "loss": []}
    combo = {"win": [0, 0], "loss": [0, 0]}      # [with follow-up, total tanks]
    spans = {"win": [], "loss": []}              # first->last play seconds

    for f in sorted(glob.glob(f"{ROOT}/replays/part-*.parquet")):
        d = pd.read_parquet(f, columns=["result", "payload_json"])
        for res, pj in zip(d["result"].values, d["payload_json"].values):
            try:
                p = json.loads(pj)
            except Exception:
                continue
            ev = p.get("events", [])
            team = [e for e in ev if e.get("kind") == "play_card" and e.get("side") == "team"]
            if len(team) < 4:
                continue
            win = res == "victory"
            k = "win" if win else "loss"
            ts = [e["time_seconds"] for e in team]
            spans[k].append(ts[-1] - ts[0])

            # 1. combo rate over tank plays
            for i, e in enumerate(team):
                if str(e.get("card_key", "")).split("-ev")[0] in TANKS:
                    combo[k][1] += 1
                    nxt = team[i + 1]["time_seconds"] - e["time_seconds"] if i + 1 < len(team) else 99
                    if nxt <= 5.0:
                        combo[k][0] += 1

            # 2. alone share
            alone = 0
            for i, t in enumerate(ts):
                prev = t - ts[i - 1] if i else 99
                nxt = ts[i + 1] - t if i + 1 < len(ts) else 99
                if prev > 3.0 and nxt > 3.0:
                    alone += 1
            agg[k]["plays"] += len(team)
            agg[k]["alone"] += alone

            # 3. forward share
            for e in team:
                g = (e.get("coordinates") or {}).get("grid_cell_floor") or {}
                if g.get("y") is None:
                    continue
                agg[k]["placed"] += 1
                if g["y"] < RIVER:
                    agg[k]["forward"] += 1

            # 4. defence lag: opponent play -> our next play
            opp = [e["time_seconds"] for e in ev if e.get("kind") == "play_card" and e.get("side") == "opponent"]
            for t in opp:
                later = [x for x in ts if x > t]
                if later:
                    dt = later[0] - t
                    if dt <= 15:
                        lags[k].append(dt)

    out = {}
    for k in ("win", "loss"):
        a = agg[k]
        out[k] = {
            "battles": sum(1 for _ in ()) or None,
            "plays": a["plays"],
            "alone_rate": round(a["alone"] / a["plays"], 3) if a["plays"] else None,
            "forward_share": round(a["forward"] / a["placed"], 3) if a["placed"] else None,
            "combo_rate": round(combo[k][0] / combo[k][1], 3) if combo[k][1] else None,
            "tanks": combo[k][1],
            "defence_lag_s": round(statistics.median(lags[k]), 2) if lags[k] else None,
            "play_span_s": round(statistics.median(spans[k]), 1) if spans[k] else None,
        }
    print(json.dumps(out, indent=1))
    with open("/Users/jerryho/.hermes/cache/scratch/cra/data/policy_split.json", "w") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
