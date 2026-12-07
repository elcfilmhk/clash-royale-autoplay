"""Live state -> RoyaleSim snapshot, so the rollout search can run on the device.

The missing half of the search planner: `simlab/search_policy.py` can score a candidate play by simulating
it, but only if it starts from the real board. RoyaleSim's `reset()` accepts `spawns`, `tower_hp` and
`elixir_milli`, so a pixel-sensed frame can be materialised:

    spawns     (team, card_id, x, y, hp or -1)   -- our units and the ONNX-detected enemy units
    tower_hp   [[k...], [k...]]                  -- read from the tower bars (or left full)
    elixir     milli                             -- the only number our elixir reader already trusts

What this cannot reproduce (and must be labelled approximate): the opponent's hand and elixir, the exact
HP of a unit mid-fight, and any unit the detector missed. It is a *position evaluator*, not a replay.
"""
import os
import sys
import time

import royalesim

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "simlab"))
import sim as S

TOWER_FULL = {"king": 4824, "princess": 3052}

# Screen/OCR names -> RoyaleSim catalogue names (the catalogue says "Archer", the game says "Archers").
ALIASES = {
    "Archers": "Archer",
    "Mini P.E.K.K.A": "MiniPekka",
    "Mini Pekka": "MiniPekka",
    "P.E.K.K.A": "Pekka",
    "Mega Minion": "MegaMinion",
    "Goblin Barrel": "GoblinBarrel",
    "Skeleton Army": "SkeletonArmy",
    "Baby Dragon": "BabyDragon",
}


def _cid(name):
    try:
        return S.card_id(ALIASES.get(name, name))
    except Exception:
        return None


def build(my_units, foe_units, elixir, tower_hp=None, deck=None, hand=None):
    """my_units/foe_units: dicts with card (catalogue name), tx/ty in tiles, optional hp.

    tower_hp: [[king, left, right] for team 0, same for team 1]; None leaves them full.

    hand: the live hand, slot order. RoyaleSim deals the first four cards of the deck in order when
    `shuffle=0`, so the deck is built as `hand + fillers`; that makes hand slot i in the snapshot the same
    card as hand slot i on screen. Without it the planner scores a rollout of whichever card the rebuilt
    deck happens to deal, which silently invalidates every placement decision.

    Returns a Battle, or None if the state cannot be materialised.
    """
    ids = [_cid(n) for n in (deck or S.OUR_DECK)]
    if hand:
        hand_ids = [_cid(n) for n in hand]
        if any(i is None for i in hand_ids):
            return None
        fill = [i for i in ids if i is not None and i not in hand_ids]
        ids = list(hand_ids) + fill
        ids = ids[:8]
        if len(ids) != 8 or len(set(ids)) != 8:
            return None
    if any(i is None for i in ids):
        return None
    spawns = []
    for team, units in ((0, my_units), (1, foe_units)):
        for u in units:
            cid = _cid(u.get("card") or "")
            if cid is None:
                continue
            if cid not in ids:                      # enemy card we do not own: still spawnable by id
                pass
            x = int(max(0.5, min(17.5, u["tx"])) * S.TILE)
            y = int(max(0.5, min(31.5, u["ty"])) * S.TILE)
            hp = int(u.get("hp") or -1)
            spawns.append((team, cid, x, y, hp))
    hp = tower_hp or [[TOWER_FULL["king"], TOWER_FULL["princess"], TOWER_FULL["princess"]],
                      [TOWER_FULL["king"], TOWER_FULL["princess"], TOWER_FULL["princess"]]]

    def attempt(rows):
        b = royalesim.Battle(card_names=None, slot_of_k=[[0, 1, 2], [0, 1, 2]])
        b.reset(seed=0, decks=[ids, ids], shuffle=0, start_tick=200,
                elixir_milli=[int(elixir * 1000), 5000], tower_hp=hp, spawns=rows)
        return b

    try:
        return attempt(spawns)
    except Exception as e:
        # A unit detected over the river cannot be spawned ("Water"); dropping it is better than losing
        # the whole snapshot and silently reverting to the rule's cell for that decision.
        river = [s for s in spawns if 15.0 <= s[3] / S.TILE <= 17.0]
        if not river:
            print("build failed:", e)
            return None
        try:
            return attempt([s for s in spawns if s not in river])
        except Exception as e2:
            print("build failed:", e2)
            return None


def main():
    """Smoke test: materialise two units and a damaged tower, then step and time it."""
    mine = [dict(card="Knight", tx=6.0, ty=6.0, hp=None)]
    foes = [dict(card="Giant", tx=7.0, ty=12.0, hp=None), dict(card="Musketeer", tx=9.0, ty=14.0, hp=None)]
    hp = [[TOWER_FULL["king"], 1800, TOWER_FULL["princess"]],
          [TOWER_FULL["king"], TOWER_FULL["princess"], 900]]
    t0 = time.time()
    b = build(mine, foes, 8.4, hp)
    dt_build = (time.time() - t0) * 1000
    if b is None:
        raise SystemExit("could not build")
    import json
    st = json.loads(b.state_json())
    units = [e for e in st["entities"] if dict(zip(royalesim.ENTITY_FIELDS, e))["card_id"] >= 0]
    t0 = time.time()
    b.step([], 60)
    dt_step = (time.time() - t0) * 1000
    print(f"build {dt_build:.1f} ms | step 60 ticks {dt_step:.1f} ms | units placed {len(units)} "
          f"| elixir {st['players'][0]['elixir_milli']/1000:.2f} | towers {st['players'][0]['tower_hp']}")


if __name__ == "__main__":
    main()
