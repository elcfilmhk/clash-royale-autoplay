"""Simulator ports of the strategies the bot actually ships, so offline numbers mean something.

`autoplay/strategy.py` holds the live policy as data (screen pixels, 800x1340). This file is the same
policy in RoyaleSim tiles, on the deck the account actually owns:

    Knight, Archer, Minions, Arrows, Fireball, Giant, MiniPekka, Musketeer

Pixel -> tile conversion (SKILL.md, "Fitting placement per card"): own-frame depth
`y' = (1340 - y_px) / 41.875`, where y' = 0 is our back wall and y' = 16 the river. A team-1 unit
mirrors to `32 - y'`.

    v7.3 giant-first  cycle_y 838 -> 12.0   Giant 754 -> 14.0   Minions 796 -> 13.0
                      Archers/Musketeer 1047 -> 7.0   Fireball 420 -> 22.0   Arrows 460 -> 21.0
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import sim as S
from opponents import band_y, depth, in_own_half

OUR_DECK = ["Knight", "Archer", "Minions", "Arrows", "Fireball", "Giant", "MiniPekka", "Musketeer"]

# own-frame y (0 = our back wall, 16 = river) from the shipped per-card placement table
CYCLE_Y = {"Giant": 14.0, "MiniPekka": 14.0, "Knight": 12.0, "Minions": 13.0,
           "Archer": 7.0, "Musketeer": 7.0, "Fireball": 22.0, "Arrows": 21.0}

ANTI_AIR = {"Musketeer", "Archer", "Minions"}


def cost(n):
    return S.card_info(n)["elixir"]


def y_for(team, own_y):
    return band_y(team, own_y if team == 0 else 32.0 - own_y)


def x_for(team, lane):
    return 6.5 if lane == 0 else 11.5


def weakest_lane(v):
    ts = [u for u in v.foe_towers if u["tower_slot"] in (1, 2)]
    if len(ts) < 2:
        return 0
    return 0 if min(ts, key=lambda u: u["hp"])["tx"] < 9 else 1


def _spell_target(team, v, foes):
    return [f for f in foes if not in_own_half(team, f)]


def v73_giant_first(name="v7.3 giant-first"):
    """Port of Strategy v7.3.0: hold-and-defend, corpus placement, Giant at 9 elixir on a clear field."""
    stats = {}

    def log(k):
        stats[k] = stats.get(k, 0) + 1

    def p(team, st, v, rng):
        e = v.me["elixir"]
        hand = [h["name"] for h in v.me["hand"]]
        mine = [u for u in v.units if u["team"] == team and u["kind"] in ("TROOP", "BUILDING")]
        foes = [u for u in v.units if u["team"] != team and u["kind"] in ("TROOP", "BUILDING")]
        threats = [f for f in foes if in_own_half(team, f)]
        lane = weakest_lane(v)

        # 1. spells on a cluster that has crossed (spell_finish_below = 0 in the shipped strategy)
        for s, need in (("Fireball", 2), ("Arrows", 3)):
            if s in hand and e + 1e-9 >= cost(s):
                tgt = _spell_target(team, v, foes)
                if len(tgt) >= need:
                    cx = sum(f["tx"] for f in tgt) / len(tgt)
                    cy = sum(f["ty"] for f in tgt) / len(tgt)
                    log(f"spell:{s}")
                    return (s, cx, cy)

        # 2. defence — air-aware, at the threat (defend_intercept_dy = 0)
        if threats:
            flyers = [t for t in threats if t["flying"]]
            pool = flyers if flyers else threats
            t = max(pool, key=lambda u: (depth(team, u), u["hp"]))
            order = ["MiniPekka", "Knight", "Musketeer", "Minions", "Archer"]
            if flyers:
                anti = [c for c in order if c in ANTI_AIR]
                order = anti + [c for c in order if c not in anti]
            pick = next((c for c in order if c in hand and e + 1e-9 >= cost(c) + 2.0), None)
            if pick:
                log(f"defend:{pick}")
                return (pick, t["tx"], band_y(team, t["ty"]))

        # 3. the Giant, on a clear field at 9 elixir
        if "Giant" in hand and e >= 9.0 and not foes:
            log("push:giant")
            return ("Giant", x_for(team, lane), y_for(team, 14.0))

        # 4. cycle at cycle_at = 8.0, per-card depth
        if e >= 8.0:
            cheap = sorted([h for h in v.me["hand"] if h["kind"] == "TROOP"
                            and h["name"] in CYCLE_Y], key=lambda h: h["cost"])
            if cheap:
                c = cheap[0]["name"]
                log(f"cycle:{c}")
                return (c, x_for(team, lane), y_for(team, CYCLE_Y.get(c, 12.0)))

        log("hold")
        return None

    p.stats = stats
    p.name = name
    return p


def cycle_only(name="cycle-only"):
    """The control: cheapest troop at the back, nothing else (v6.3 semantics, defence/spells off)."""
    stats = {}

    def log(k):
        stats[k] = stats.get(k, 0) + 1

    def p(team, st, v, rng):
        e = v.me["elixir"]
        cheap = sorted([h for h in v.me["hand"] if h["kind"] == "TROOP"], key=lambda h: h["cost"])
        if cheap and e + 1e-9 >= cheap[0]["cost"]:
            c = cheap[0]["name"]
            log(f"cycle:{c}")
            return (c, x_for(team, rng.choice([0, 1])), y_for(team, CYCLE_Y.get(c, 12.0)))
        log("idle")
        return None

    p.stats = stats
    p.name = name
    return p


if __name__ == "__main__":
    print("v7.3 port deck:", OUR_DECK)
    for c in OUR_DECK:
        print(f"  {c:10} cost={cost(c)} own-frame y={CYCLE_Y.get(c)}")
