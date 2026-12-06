"""What do 156k top-ladder replays say that our bot's own logs cannot?

Everything here is measured against the IL_Replay_1115 extract (battles.parquet / plays.parquet).
Coordinates are RoyaleAPI raw units, x 0..18000, y 0..32000, per-side (raw y small = that side's own half).
"""
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np
import pandas as pd

SRC = "/Volumes/Mac_extended2/cr-replays/IL_Replay_1115/extracted"
B = pd.read_parquet(os.path.join(SRC, "battles.parquet"))
P = pd.read_parquet(os.path.join(SRC, "plays.parquet"))

WIN_CON = {
    "giant": "Giant beatdown", "giant-skeleton": "Giant beatdown", "royal-giant": "Royal Giant",
    "hog-rider": "Hog cycle", "miner": "Miner chip", "goblin-barrel": "Bait",
    "goblin-drill": "Drill", "x-bow": "Siege", "mortar": "Siege", "balloon": "Balloon",
    "lava-hound": "LavaLoon", "electro-giant": "E-Giant", "golem": "Golem",
    "graveyard": "Graveyard", "ram-rider": "Ram Rider", "battle-ram": "Ram Rider",
    "goblin-giant": "Goblin Giant", "pekka": "PEKKA bridge", "elite-barbarians": "E-Barbs",
    "three-musketeers": "3M", "sparky": "Sparky", "skeleton-barrel": "Bait",
    "wall-breakers": "Wall Breakers", "goblin-machine": "Goblin Machine",
}

def archetype(deck: str) -> str:
    cards = set(deck.split("|"))
    for key, name in WIN_CON.items():
        if key in cards:
            return name
    return "other"


def section(t):
    print("\n" + "=" * 78)
    print(t)
    print("=" * 78)


# ---------------------------------------------------------------- sanity / orientation
section("0. orientation check")
for card in ("inferno-tower", "cannon", "goblin-drill", "fireball", "giant"):
    s = P[P.card == card]
    if len(s):
        print(f"  {card:16s} n={len(s):7d}  median y={s.y.median():7.0f}  median x={s.x.median():6.0f}")

# ---------------------------------------------------------------- tempo
section("1. tempo: does the winning side act more, and earlier?")
P["minute"] = P.t / 60.0
side_tempo = (P.groupby(["replay_tag", "side"])
                .agg(plays=("card", "size"), first=("t", "min"), dur=("t", "max"))
                .reset_index())
side_tempo["ppm"] = side_tempo.plays / (side_tempo.dur.clip(lower=30) / 60.0)
t = B.merge(side_tempo, left_on=["replay_tag"], right_on=["replay_tag"])
t = t[t.side == "team"]
win = t[t.result == "victory"]; loss = t[t.result == "defeat"]
print(f"  winning side: {win.plays.mean():5.1f} plays  {win.ppm.mean():5.1f} ppm  first play {win['first'].mean():5.1f}s")
print(f"  losing  side: {loss.plays.mean():5.1f} plays  {loss.ppm.mean():5.1f} ppm  first play {loss['first'].mean():5.1f}s")
print(f"  our bot      : 29-39 plays, ~10-27 ppm, first play ~2-6 s (from runs/*.log)")

# ---------------------------------------------------------------- archetypes
section("2. which archetypes actually win at this level")
B["arch_team"] = B.team_deck.map(archetype)
B["arch_opp"] = B.opp_deck.map(archetype)
w = B[B.result.isin(["victory", "defeat"])].copy()
w["won"] = (w.result == "victory").astype(int)
g = w.groupby("arch_team").agg(n=("won", "size"), wr=("won", "mean")).query("n >= 400").sort_values("wr", ascending=False)
print(f"  {'archetype':22s} {'battles':>8s} {'win%':>6s}")
for a, r in g.iterrows():
    print(f"  {a:22s} {int(r.n):8d} {100*r.wr:6.1f}")
print(f"\n  league mix: {dict(Counter(B.league).most_common(4))}")

# ---------------------------------------------------------------- our deck family
section("3. our deck (Giant + Musketeer + Knight + Archers + Minions + Spear Goblins + Fireball + Mini PEKKA)")
OURS = {"giant", "musketeer", "knight", "archers", "minions", "spear-goblins", "fireball", "mini-pekka"}
def has_core(deck, core):
    c = set(deck.split("|"))
    return len(c & core) >= 6
sel = w[w.team_deck.map(lambda d: has_core(d, OURS)) | w.opp_deck.map(lambda d: has_core(d, OURS))]
print(f"  battles with >=6 of our 8 cards on either side: {len(sel)}")
if len(sel):
    same = sel[sel.team_deck.map(lambda d: has_core(d, OURS))]
    print(f"  when WE hold that deck: {len(same)} battles, win {100*same.won.mean():.1f}%")

# ---------------------------------------------------------------- placement: defence
section("4. where do winners place defensive cards? (own half, y < 16000)")
OUR_CARDS = ["musketeer", "archers", "knight", "minions", "mini-pekka", "giant", "fireball", "spear-goblins"]
print(f"  {'card':16s} {'n':>7s} {'x med':>6s} {'y med':>6s} {'y 10-90%':>12s}")
for card in OUR_CARDS:
    s = P[(P.card == card) & (P.y < 16000)]
    if len(s) < 500:
        continue
    print(f"  {card:16s} {len(s):7d} {s.x.median():6.0f} {s.y.median():6.0f} "
          f"{s.y.quantile(.1):5.0f}-{s.y.quantile(.9):5.0f}")

section("5. where do winners place these cards ATTACKING? (y >= 16000)")
for card in OUR_CARDS:
    s = P[(P.card == card) & (P.y >= 16000)]
    if len(s) < 500:
        continue
    print(f"  {card:16s} n={len(s):7d}  x med {s.x.median():6.0f}  y med {s.y.median():6.0f}")

# ---------------------------------------------------------------- support pairing
section("6. after a tank goes down, how soon does support follow?")
tanks = {"giant", "golem", "lava-hound", "electro-giant", "royal-giant", "pekka", "goblin-giant"}
gaps, dists = [], []
for tag, grp in P.groupby("replay_tag"):
    grp = grp.sort_values("t")
    for i, r in grp.iterrows():
        if r.card in tanks:
            nxt = grp[(grp.side == r.side) & (grp.t > r.t) & (grp.t <= r.t + 8)]
            if len(nxt):
                n2 = nxt.iloc[0]
                gaps.append(n2.t - r.t)
                dists.append(abs(n2.x - r.x) / 1000.0)
            else:
                gaps.append(np.nan); dists.append(np.nan)
gaps = pd.Series(gaps).dropna(); dists = pd.Series(dists).dropna()
if len(gaps):
    print(f"  tank plays analysed: {len(gaps)}")
    print(f"  support within 8 s: {100*(gaps<=8).mean():.0f}%   median gap {gaps.median():.1f}s  "
          f"25-75% {gaps.quantile(.25):.1f}-{gaps.quantile(.75):.1f}s")
    print(f"  horizontal distance of that first follow-up: median {dists.median():.1f}k units (~{dists.median()/2:.1f} tiles)")
print("  our bot: support gap measured from runs/*.log (SUPPORT branch logs the join).")

section("7. spell usage: how often do winners fire a spell, and where?")
spells = ["fireball", "the-log", "arrows", "zap", "poison", "lightning", "rocket", "snowball", "tornado"]
for card in spells:
    s = P[P.card == card]
    if len(s) < 500:
        continue
    per_match = len(s) / B.shape[0]
    enemy_side = (s.y >= 16000).mean()
    print(f"  {card:10s} n={len(s):7d}  {per_match:.2f} per battle  {100*enemy_side:3.0f}% cast on enemy side")
