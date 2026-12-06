"""Top-ladder replays vs our own bot: the same measurements on both, side by side.

Source A: IL_Replay_1115 (156,160 Ultimate/Royal Champion battles, 10.97M plays, 20 Hz).
Source B: our own runs/*.log (the bot's decisions and the screen coordinates it actually used).

World coordinates in A are shared by both players: team's own half is y < 16000, the opponent's own
half is the mirror. Everything below is folded into OWN-RELATIVE arena tiles (1 tile = 1000 units,
18 x 32 arena, own half = y 0..16 from our back wall to the river).

To compare with B, own-relative tiles are mapped onto our 800x1340 screen: the river sits at screen
y=520 and the back of our half at y=1200, so  screen_y = 520 + (16 - own_y) * 42.5.
"""
import glob
import os
import re
import sys
from collections import Counter

import numpy as np
import pandas as pd

SRC = "/Volumes/Mac_extended2/cr-replays/IL_Replay_1115/extracted"
LOGS = "/Users/jerryho/.hermes/cache/scratch/cra/runs"
HALF = 16000.0
SCREEN_RIVER, SCREEN_BACK = 520.0, 1200.0
PPM_Y = (SCREEN_BACK - SCREEN_RIVER) / 16.0      # 42.5 px per tile


def to_own(df):
    """Fold both perspectives into own-relative world units (y small = own back wall)."""
    m = df.side == "opponent"
    df = df.copy()
    df["oy"] = np.where(m, 32000 - df.y, df.y)
    df["ox"] = np.where(m, 18000 - df.x, df.x)
    df["tile_y"] = df.oy / 1000.0
    df["tile_x"] = df.ox / 1000.0
    df["defensive"] = df.oy < HALF
    df["screen_y"] = SCREEN_RIVER + (16 - df.tile_y) * PPM_Y
    df["screen_x"] = df.tile_x / 18.0 * 800.0
    return df


def section(t):
    print("\n" + "=" * 80)
    print(t)
    print("=" * 80)


B = pd.read_parquet(os.path.join(SRC, "battles.parquet"))
P = to_own(pd.read_parquet(os.path.join(SRC, "plays.parquet")))

OURS = ["giant", "musketeer", "knight", "archers", "minions", "spear-goblins", "fireball", "mini-pekka"]

# ---------------------------------------------------------------- our bot, from its own logs
section("A. our bot: where does it actually put cards? (from runs/*.log)")
act = re.compile(r"t=[\d.]+s\s+(\w[\w\- ]*?)\s+.*?->\s*([\w. ]+?)\s*\(\d\)\s*@\((\d+),\s*(\d+)\)")
rows = []
for f in glob.glob(os.path.join(LOGS, "*.log")):
    for l in open(f, errors="replace"):
        m = act.search(l)
        if m:
            rows.append({"mode": m.group(1).strip(), "card": m.group(2).strip(),
                         "x": int(m.group(3)), "y": int(m.group(4))})
bot = pd.DataFrame(rows)
print(f"  parsed {len(bot)} deploys from our logs")
if len(bot):
    bot["card_key"] = (bot.card.str.lower()
                       .str.replace(" ", "-", regex=False)
                       .str.replace("p.e.k.k.a", "pekka", regex=False))
    g = bot.groupby(["mode"]).agg(n=("y", "size"), y_med=("y", "median"), x_med=("x", "median"))
    print(f"  {'mode':18s} {'n':>5s} {'x med':>6s} {'y med':>6s}")
    for mode, r in g.iterrows():
        print(f"  {mode:18s} {int(r.n):5d} {r.x_med:6.0f} {r.y_med:6.0f}")
    d = bot[bot["mode"].str.contains("DEFEND", na=False)]
    if len(d):
        print(f"  defensive plays: n={len(d)}  y median {d.y.median():.0f}  "
              f"10-90% {d.y.quantile(.1):.0f}-{d.y.quantile(.9):.0f}")

# ---------------------------------------------------------------- top ladder, same cards
section("B. top ladder: where do these cards go when DEFENDING, and where when ATTACKING?")
print(f"  {'card':16s} {'def n':>7s} {'def tile_y':>10s} {'def ->screen_y':>14s} {'atk n':>7s} {'atk tile_y':>10s}")
for c in OURS:
    s = P[P.card == c]
    if not len(s):
        continue
    d = s[s.defensive]; a = s[~s.defensive]
    print(f"  {c:16s} {len(d):7d} {d.tile_y.median():10.1f} {d.screen_y.median():14.0f} "
          f"{len(a):7d} {a.tile_y.median():10.1f}")

section("C. our bot's defensive y, converted to the same tile scale, next to the top-ladder median")
if len(bot):
    d = bot[bot["mode"].str.contains("DEFEND", na=False)]
    if len(d):
        tile = (SCREEN_RIVER - d.y) / PPM_Y + 16
        print(f"  our bot defends at screen y median {d.y.median():.0f}  ->  own tile_y {tile.median():.1f}")
        print(f"  top ladder defends at                     screen y median "
              f"{P[P.defensive].screen_y.median():.0f}  ->  own tile_y {P[P.defensive].tile_y.median():.1f}")

# ---------------------------------------------------------------- tempo
section("D. tempo: plays per minute and first-play time")
st = P.groupby(["replay_tag", "side"]).agg(plays=("card", "size"), first=("t", "min"), last=("t", "max")).reset_index()
t = B.merge(st, on="replay_tag")
t = t[t.side == "team"]
for label, sub in (("winner", t[t.result == "victory"]), ("loser", t[t.result == "defeat"])):
    print(f"  {label:7s} {sub.plays.mean():5.1f} plays  first play {sub['first'].mean():5.1f}s  match {sub['last'].mean():5.0f}s")
if len(bot):
    print(f"  our bot {len(bot)/max(1,len(glob.glob(os.path.join(LOGS,'*.log')))):5.1f} deploys per logged match "
          f"(see per-block tables for exact counts)")

# ---------------------------------------------------------------- archetype
section("E. archetype win rates at this level (>=400 battles)")
WIN_CON = {"giant": "Giant beatdown", "royal-giant": "Royal Giant", "hog-rider": "Hog cycle",
           "miner": "Miner chip", "goblin-drill": "Drill", "x-bow": "Siege", "mortar": "Siege",
           "balloon": "Balloon", "lava-hound": "LavaLoon", "electro-giant": "E-Giant",
           "golem": "Golem", "graveyard": "Graveyard", "battle-ram": "Ram Rider",
           "pekka": "PEKKA bridge", "goblin-giant": "Goblin Giant", "three-musketeers": "3M"}
def arch(deck):
    c = set(deck.split("|"))
    for k, v in WIN_CON.items():
        if k in c:
            return v
    return "other"
w = B[B.result.isin(["victory", "defeat"])].copy()
w["won"] = (w.result == "victory").astype(int)
w["arch"] = w.team_deck.map(arch)
g = w.groupby("arch").agg(n=("won", "size"), wr=("won", "mean")).query("n>=400").sort_values("wr", ascending=False)
for a, r in g.iterrows():
    print(f"  {a:16s} {int(r.n):7d} {100*r.wr:5.1f}%")

# ---------------------------------------------------------------- how often our 8 cards appear
section("F. how common are OUR cards at the top, and what do decks around Giant look like?")
for c in OURS:
    share = B.team_deck.str.contains(rf"(^|\|){re.escape(c)}(\||$)").mean()
    print(f"  {c:16s} appears in {100*share:5.1f}% of top-ladder decks")
giant_decks = B[B.team_deck.str.contains(r"(^|\|)giant(\||$)")]
print(f"\n  Giant decks: {len(giant_decks)}")
coc = Counter()
for d in giant_decks.team_deck.head(40000):
    for c in d.split("|"):
        coc[c] += 1
print("  most common partners:", [f"{c} {100*n/len(giant_decks):.0f}%" for c, n in coc.most_common(10)])
