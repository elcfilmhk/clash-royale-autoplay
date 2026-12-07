"""Reactive archetype opponents — the instrument the replay corpus cannot provide.

Why this file exists
-------------------
`replay_opponents.py` scripts a human's recorded plays, so that side cannot answer a push we did not
cause; measured win rates there are a proxy, and the archetype screen (`archetypes.py`) spreads only
74-82%, which is too narrow to test "should the strategy change with the opponent's deck".

This module supplies opponents that *react*: each is a policy over its own 8-card deck with a defence
branch driven by our board, an archetype-specific win condition, and a counterpush. Five archetypes
(beatdown, air, cycle/hog, spellbait, siege) so an adaptive candidate has something to detect and
something to change.

Contract matches `runner.py`: policy(team, state, view, rng) -> (card_name, tile_x, tile_y) | None.

Geometry (measured on royalesim 0.1.63, `_probe_legal.py`)
  * team 0 lives at LOW y: troop deploys legal y 2..14; water starts at y=15.
  * team 1 lives at HIGH y: troop deploys legal y 20..29.
  * the old harness clamped defence to y>=17 for team 1, which is water, so those commands were
    silently rejected (`check_deploy` -> 6). Bands below are the measured ones.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import sim as S

# --- measured deploy bands ---------------------------------------------------
BAND = {0: (2.0, 14.0), 1: (20.0, 30.0)}


def cost(n):
    return S.card_info(n)["elixir"]


def band_y(team, y):
    lo, hi = BAND[team]
    return max(lo, min(hi, y))


def toward_own(team, y, d):
    """Move `y` `d` tiles toward our own towers (team 0 = down, team 1 = up)."""
    return y - d if team == 0 else y + d


def in_own_half(team, u):
    return u["ty"] < 16 if team == 0 else u["ty"] > 16


def bridge_y(team):
    return 13.8 if team == 0 else 20.2


def back_y(team):
    return 3.2 if team == 0 else 28.8


def lane_x(lane):
    return 6.0 if lane == 0 else 12.0


def lane_of(tx):
    return 0 if tx < 9 else 1


def depth(team, u):
    """How far a unit of `team` has advanced toward the enemy (bigger = more advanced)."""
    return u["ty"] if team == 0 else (32.0 - u["ty"])


def weakest_lane(v):
    ts = [u for u in v.foe_towers if u["tower_slot"] in (1, 2)]
    if len(ts) < 2:
        return 0
    return lane_of(min(ts, key=lambda u: u["hp"])["tx"])


# --- archetype definitions ---------------------------------------------------
# Each deck is 8 cards that exist in royalesim 0.1.63. `win` is the card the push is built around,
# `push_at` the elixir gate, `style` where the win condition is first placed, `defence` the ordered
# answer list (anti-air cards first when the threat flies), `support` what escorts the win condition.

ARCHETYPES = {
    "beatdown": dict(
        deck=["Golem", "BabyDragon", "MegaMinion", "Musketeer", "Knight", "Bats", "Fireball", "Zap"],
        win="Golem", push_at=8.5, reserve=6.0, style="back",
        defence=["MegaMinion", "Knight", "BabyDragon", "Bats", "Musketeer"],
        support=["BabyDragon", "MegaMinion", "Musketeer"],
        spells=["Fireball", "Zap"], spell_need={"Fireball": 2, "Zap": 3},
        counterpush=True,
    ),
    "air": dict(
        deck=["LavaHound", "Balloon", "Minions", "Bats", "MegaMinion", "Knight", "Fireball", "Zap"],
        win="LavaHound", push_at=7.0, reserve=5.0, style="back",
        defence=["MegaMinion", "Bats", "Minions", "Knight"],
        support=["Balloon", "Minions", "Bats"],
        spells=["Fireball", "Zap"], spell_need={"Fireball": 2, "Zap": 3},
        counterpush=False,
    ),
    "cycle": dict(
        deck=["HogRider", "Knight", "Musketeer", "Goblins", "Skeletons", "Cannon", "Fireball", "Zap"],
        win="HogRider", push_at=5.0, reserve=3.0, style="bridge",
        defence=["Cannon", "Knight", "Goblins", "Musketeer", "Skeletons"],
        support=["Musketeer", "Goblins"],
        spells=["Fireball", "Zap"], spell_need={"Fireball": 2, "Zap": 3},
        counterpush=True,
    ),
    "spellbait": dict(
        deck=["GoblinBarrel", "GoblinGang", "SkeletonArmy", "Princess", "Bats", "Knight", "Fireball", "Zap"],
        win="GoblinBarrel", push_at=3.0, reserve=0.0, style="barrel",
        defence=["Knight", "GoblinGang", "SkeletonArmy", "Bats", "Princess"],
        support=["Knight", "Princess"],
        spells=["Fireball", "Zap"], spell_need={"Fireball": 2, "Zap": 3},
        counterpush=True,
    ),
    "siege": dict(
        deck=["Mortar", "Tesla", "Knight", "Musketeer", "Goblins", "Minions", "Fireball", "Arrows"],
        win="Mortar", push_at=4.0, reserve=3.0, style="building",
        defence=["Tesla", "Knight", "Goblins", "Musketeer", "Minions"],
        support=["Knight", "Musketeer"],
        spells=["Fireball", "Arrows"], spell_need={"Fireball": 2, "Arrows": 3},
        counterpush=True,
    ),
}


def decks():
    return {k: v["deck"] for k, v in ARCHETYPES.items()}


ANTI_AIR = {"MegaMinion", "Bats", "Minions", "Musketeer", "Archer", "Archers", "Princess",
            "BabyDragon", "Wizard", "InfernoTower", "Tesla", "SuperArcher"}


def make_archetype(name):
    """A reactive policy for archetype `name`. Counters live in `.stats` so a run can prove it fired."""
    spec = ARCHETYPES[name]
    deck = spec["deck"]
    stats = {}

    def log(k):
        stats[k] = stats.get(k, 0) + 1

    def p(team, st, v, rng):
        e = v.me["elixir"]
        hand_names = [h["name"] for h in v.me["hand"]]
        hand = [n for n in hand_names if n in deck and S.card_info(n)["card_kind"] != "SPELL"]
        mine = [u for u in v.units if u["team"] == team and u["kind"] in ("TROOP", "BUILDING")]
        foes = [u for u in v.units if u["team"] != team and u["kind"] in ("TROOP", "BUILDING")]
        threats = [f for f in foes if in_own_half(team, f)]
        win_on_board = [u for u in mine if u["card"] == spec["win"]]
        win_in_hand = spec["win"] in hand_names
        win_cost = cost(spec["win"])
        # Keep the win-condition fund intact. Only defence may spend below it — otherwise the constant
        # trickle forces a one-for-one answer, elixir never banks, and an 8-cost win condition is never
        # affordable (measured: 121 "bank" decisions, max elixir 7.1, Golem never played).
        holding = win_in_hand and not win_on_board and spec["reserve"] > 0

        def funded(c):
            if e + 1e-9 < cost(c):
                return False
            if holding and c != spec["win"] and e - cost(c) < spec["reserve"]:
                return False
            return True

        # 1. value spell: only on a cluster that has crossed into THEIR half, never on our own back
        #    row, and never out of the win-condition fund.
        for s in spec["spells"]:
            if s not in hand_names or not funded(s):
                continue
            targets = [f for f in foes if not in_own_half(team, f)]
            need = spec["spell_need"].get(s, 3)
            if len(targets) >= need:
                cx = sum(f["tx"] for f in targets) / len(targets)
                cy = sum(f["ty"] for f in targets) / len(targets)
                log(f"cast:{s}")
                return (s, cx, cy)
            low = [t for t in v.foe_towers if t["tower_slot"] in (1, 2) and t["hp"] < 350]
            if low:
                log(f"finish:{s}")
                return (s, low[0]["tx"], low[0]["ty"])

        # 2. defend — the DEEPEST threat first, anti-air first when something is flying, placed on its
        #    path. Not every threat is worth a card: a lone cheap troop far from the tower is left to
        #    the towers so the elixir can bank (this is what a human does, and what makes a beatdown
        #    deck able to beatdown).
        if threats:
            tower_xs = [(t["tx"], t["ty"]) for t in v.my_towers if t["tower_slot"] in (1, 2)]
            flyers = [t for t in threats if t["flying"]]
            pool = flyers if flyers else threats
            t = max(pool, key=lambda u: (depth(team, u), u["hp"]))
            near = min(((abs(t["tx"] - tx) + abs(t["ty"] - ty)) for tx, ty in tower_xs), default=99)
            urgent = (t["hp"] >= 800 or near <= 6.5 or len(threats) >= 2
                      or spec["win"] in [u["card"] for u in threats])
            order = spec["defence"]
            if flyers:
                anti = [c for c in order if c in ANTI_AIR]
                order = anti + [c for c in order if c not in anti]
            if urgent:
                pick = next((c for c in order if c in hand_names and e + 1e-9 >= cost(c)), None)
                if pick:
                    if S.card_info(pick)["card_kind"] == "BUILDING":
                        log(f"defend:{pick}:building")
                        return (pick, 9.0, band_y(team, 8.0 if team == 0 else 24.0))
                    y = band_y(team, toward_own(team, t["ty"], 1.0))
                    log(f"defend:{pick}")
                    return (pick, t["tx"], y)
            else:
                log("hold:cheap-threat")

        # 3. commit the win condition.
        if win_in_hand and e + 1e-9 >= spec["push_at"]:
            lane = weakest_lane(v)
            if spec["style"] == "bridge":
                log("push:bridge")
                return (spec["win"], lane_x(lane), bridge_y(team))
            if spec["style"] == "barrel":
                tgt = [t for t in v.foe_towers if t["tower_slot"] in (1, 2)]
                if tgt:
                    t = min(tgt, key=lambda u: u["hp"])
                    log("push:barrel")
                    return (spec["win"], t["tx"], t["ty"])
            if spec["style"] == "building":
                log("push:building")
                return (spec["win"], lane_x(lane), band_y(team, 11.5 if team == 0 else 21.0))
            log("push:back")
            return (spec["win"], lane_x(lane), back_y(team))

        # 3b. bank for the win condition, and never leak elixir at the cap.
        if holding:
            if e + 1e-9 < spec["push_at"]:
                log("bank")
                return None

        # 4. support the win condition on its way.
        if win_on_board:
            lead = max(win_on_board, key=lambda u: depth(team, u))
            for c in spec["support"]:
                if c in hand and funded(c):
                    y = band_y(team, toward_own(team, lead["ty"], 1.6))
                    log(f"support:{c}")
                    return (c, lead["tx"], y)

        # 5. counterpush: our surviving defender walks back with an escort.
        if spec["counterpush"]:
            lead = [u for u in mine if u["kind"] == "TROOP" and not in_own_half(team, u)]
            if lead and e >= 4.0 and not threats:
                u = max(lead, key=lambda x: depth(team, x))
                for c in spec["support"]:
                    if c in hand and funded(c):
                        log(f"counter:{c}")
                        return (c, u["tx"], band_y(team, toward_own(team, u["ty"], 1.2)))

        # 6. cycle (only reached when the win condition is not in hand, or the gate is met and the
        #    push branch could not place it). Spells are never cycled into the back row.
        cheap = sorted([h for h in v.me["hand"] if h["name"] in deck and h["kind"] != "SPELL"],
                       key=lambda h: h["cost"])
        for h in cheap:
            if e + 1e-9 < h["cost"]:
                continue
            log(f"cycle:{h['name']}")
            return (h["name"], lane_x(rng.choice([0, 1])), band_y(team, back_y(team) + (0.6 if team == 0 else -0.6)))
        log("idle")
        return None

    p.stats = stats
    p.name = f"arch:{name}"
    p.archetype = name
    return p


def reference_cycle():
    """The fixed baseline this experiment compares against: cycle the cheapest troop at the back."""
    import strategies as ST
    return ST.make_policy(allowed=ST.ALL, use_push=False, name="cycle")


if __name__ == "__main__":
    print("archetypes:", ", ".join(ARCHETYPES))
    for name, spec in ARCHETYPES.items():
        print(f"  {name:10} win={spec['win']:12} avg={sum(cost(c) for c in spec['deck'])/8:.2f} "
              f"deck={','.join(spec['deck'])}")
