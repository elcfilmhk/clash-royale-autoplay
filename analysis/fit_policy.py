"""Fit a deploy policy from the IL replay corpus.

Answers three questions the bot has never been able to answer from data:
  1. How often should it play? (plays/min for winners vs losers)
  2. Where should each card go? (tile positions, winners vs losers)
  3. When must a tank be followed up? (latency from tank play to next team play)

Writes data/policy_il.json and prints the summary the strategy reads.
"""
import collections
import glob
import json
import statistics

ROOT = "/Volumes/Mac_extended2/cr-replays/IL_Replay_1115"
TANKS = {"giant", "golem", "lava-hound", "pekka", "mega-knight", "electro-giant", "goblin-giant",
         "royal-giant", "skeleton-king", "elixir-golem", "giant-skeleton", "hog-rider", "battle-ram",
         "balloon", "miner", "goblin-drill", "wall-breakers", "ram-rider"}
TILE_MIN, TILE_MAX = 0, 17


def tile_px(tx, ty):
    """Map a 18x32 arena tile to the 800x1340 screen the bot taps on.

    Measured orientation: the TEAM side is the TOP half of the replay grid (86.3% of team plays land at y<16,
    opponent 13.3%), so tile y=0 is OUR back wall and y=32 is the enemy back wall. On the screen the bot taps,
    our back is y=1180 and their back is y=300, hence the inversion below. Getting this backwards put every
    "fitted" placement on the wrong side of the arena.
    """
    px = 60 + (tx + 0.5) * (740 - 60) / 18.0
    py = 1180 - (ty + 0.5) * (1180 - 300) / 32.0
    return int(round(px)), int(round(py))


def main():
    files = sorted(glob.glob(f"{ROOT}/replays/part-*.parquet"))
    import pandas as pd

    plays_win, plays_loss = [], []
    gaps_win, gaps_loss = collections.Counter(), collections.Counter()
    first_play_win, first_play_loss = [], []
    followup = []                       # seconds from a tank play to the next team play
    pos = collections.defaultdict(lambda: collections.Counter())   # (outcome, card) -> Counter of tiles
    crowns_win = collections.Counter()
    battles = 0

    for f in files:
        d = pd.read_parquet(f, columns=["result", "payload_json"])
        for res, pj in zip(d["result"].values, d["payload_json"].values):
            try:
                p = json.loads(pj)
        # each part is small; a parse failure is a data defect, not a reason to stop the fit
            except Exception:
                continue
            ev = [e for e in p.get("events", []) if e.get("kind") == "play_card" and e.get("side") == "team"]
            if not ev:
                continue
            dur = (p.get("replay", {}).get("duration", {}) or {}).get("timeline_seconds") or 0
            if not dur or dur < 60:
                continue
            battles += 1
            win = res == "victory"
            n = len(ev)
            ppm = n / (dur / 60.0)
            (plays_win if win else plays_loss).append(ppm)
            ts = [e["time_seconds"] for e in ev]
            (first_play_win if win else first_play_loss).append(ts[0])
            gaps = [b - a for a, b in zip(ts, ts[1:]) if b > a]
            bucket = gaps_win if win else gaps_loss
            for g in gaps:
                bucket[min(int(g), 30)] += 1
            for a, b in zip(ev, ev[1:]):
                if str(a.get("card_key", "")).split("-ev")[0] in TANKS:
                    dt = b["time_seconds"] - a["time_seconds"]
                    if 0 < dt <= 20:
                        followup.append(dt)
            for e in ev:
                g = (e.get("coordinates") or {}).get("grid_cell_floor") or {}
                if g.get("x") is None:
                    continue
                key = (win, str(e.get("card_key", "")).split("-ev")[0])
                pos[key][(int(g["x"]), int(g["y"]))] += 1
            if win:
                crowns_win[int(p["battle"]["team"]["crowns"])] += 1

    def med(v):
        return round(statistics.median(v), 2) if v else None

    def pct(v, p):
        v = sorted(v)
        return round(v[int(len(v) * p)], 2) if v else None

    out = {
        "battles": battles,
        "ppm": {"win": med(plays_win), "loss": med(plays_loss),
                "win_p10": pct(plays_win, 0.1), "win_p90": pct(plays_win, 0.9)},
        "first_play_s": {"win": med(first_play_win), "loss": med(first_play_loss)},
        "followup_after_tank_s": {"median": med(followup), "p75": pct(followup, 0.75), "p90": pct(followup, 0.9),
                                  "n": len(followup)},
        "gap_p50_s": {k: med([g for g, c in (gaps_win if k == "win" else gaps_loss).items() for _ in range(c)])
                      for k in ("win", "loss")},
        "crowns_when_winning": dict(sorted(crowns_win.items())),
        "placements": {},
    }
    # modal tile per card, winners first; only cards with enough sample to be meaningful
    for (win, card), counter in pos.items():
        if not win or sum(counter.values()) < 40:
            continue
        tile, cnt = counter.most_common(1)[0]
        x, y = tile_px(*tile)
        out["placements"][card] = {"tile": list(tile), "px": [x, y], "n": sum(counter.values()),
                                   "share": round(cnt / sum(counter.values()), 3)}

    with open("/Users/jerryho/.hermes/cache/scratch/cra/data/policy_il.json", "w") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)

    print(json.dumps({k: v for k, v in out.items() if k != "placements"}, ensure_ascii=False, indent=1))
    print(f"\nplacements fitted for {len(out['placements'])} cards")
    for c in ("giant", "mini-pekka", "musketeer", "archers", "minions", "knight", "fireball"):
        if c in out["placements"]:
            p = out["placements"][c]
            print(f"  {c:14s} tile{p['tile']} -> px{p['px']}  n={p['n']} share={p['share']}")


if __name__ == "__main__":
    main()
