"""What real players actually do with placement — fitted from the HuggingFace replay corpus.

The bot's placement was one hand-tuned constant, (250,900), for every card. This script answers the obvious
question with data instead of opinion: where do the humans in 5,000 ladder replays put each card?

    corpus : il_actions0.parquet, 332,607 play_card actions (5,000 replays)
    frame  : grid_x 0-17, grid_y 0-31; each side's own back wall is y=0 after mirroring the opponent's half
             (y' = 31 - y, x' = 17 - x), so both sides are directly comparable; the river is y=16

    python placement_stats.py            # per-card medians + how close to the river humans place
    python placement_stats.py --json     # machine-readable, used to set cycle_y_by_name in strategy.py

Measured (own frame):
  Giant 14, Mini P.E.K.K.A 14, Minions 13, Knight 12   -- pushed up to the river
  Skeletons 11
  Archers 7, Musketeer 7                               -- held at the back
  Arrows 21, Fireball 22                               -- cast on the *enemy* side
  troops: median 6 tiles from the river, 43% within 4 tiles of it, lanes 50/50
"""
import argparse
import json
import os

import pandas as pd

DATA = os.path.expanduser("~/.hermes/cache/scratch/cra-strategy/02-work/il_actions0.parquet")
CARDS = ["giant", "mini-pekka", "knight", "minions", "skeletons", "archers", "musketeer",
         "arrows", "fireball", "hog-rider", "mega-knight"]
SPELLS = {"arrows", "fireball", "zap", "the-log", "earthquake", "poison", "rocket", "lightning",
          "snowball", "barbarian-barrel", "giant-snowball", "tornado", "mirror", "rage", "clone", "freeze"}


def frame():
    df = pd.read_parquet(DATA)
    d = df[df["kind"].eq("play_card")]
    opp = d[d["side"].eq("opponent")].copy()
    opp["x2"], opp["y2"] = 17 - opp["grid_x"], 31 - opp["grid_y"]
    team = d[d["side"].eq("team")].copy()
    team["x2"], team["y2"] = team["grid_x"], team["grid_y"]
    return d, pd.concat([team, opp])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    d, both = frame()
    out = {"plays": int(len(d)), "replays": int(d["replay_tag"].nunique()), "cards": {}}
    g = (both[both["card_key"].isin(CARDS)]
         .groupby("card_key")
         .agg(n=("y2", "size"), x=("x2", "median"), y=("y2", "median"),
              y25=("y2", lambda v: v.quantile(.25)), y75=("y2", lambda v: v.quantile(.75))))
    for k, r in g.iterrows():
        out["cards"][k] = {"n": int(r["n"]), "x": float(r["x"]), "y": float(r["y"]),
                           "y25": float(r["y25"]), "y75": float(r["y75"])}
    troop = both[~both["card_key"].isin(SPELLS)]
    dist = (troop["y2"] - 16).abs()
    out["troops"] = {"median_from_river": float(dist.median()),
                     "within_4_river_pct": float(100 * (dist <= 4).mean()),
                     "deeper_than_9_pct": float(100 * (dist >= 9).mean())}
    out["lanes"] = {"left_pct": float(100 * (both["x2"] < 8.5).mean()),
                    "right_pct": float(100 * (both["x2"] > 8.5).mean())}

    if a.json:
        print(json.dumps(out, indent=1))
        return 0

    print(f"{out['plays']:,} play_card actions over {out['replays']:,} replays")
    print(f"{'card':12} {'n':>7} {'x':>5} {'y':>5}  IQR")
    for k, v in sorted(out["cards"].items(), key=lambda kv: kv[1]["y"]):
        print(f"{k:12} {v['n']:7} {v['x']:5.1f} {v['y']:5.1f}  {v['y25']:.0f}-{v['y75']:.0f}")
    t = out["troops"]
    print(f"\ntroops: median {t['median_from_river']:.1f} tiles from the river | "
          f"{t['within_4_river_pct']:.0f}% within 4 tiles | {t['deeper_than_9_pct']:.0f}% deeper than 9")
    print(f"lanes: left {out['lanes']['left_pct']:.0f}% / right {out['lanes']['right_pct']:.0f}%")
    print("\nscreen y for our half (1340 px screen, 41.875 px/tile, our back at the bottom):"
          "  y_px = 1340 - y_tiles*41.875")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
