"""Cell planner: the rules choose the card, the simulator chooses where to put it.

Geometry warning (this cost one live match, 0-14667): **the simulator's y axis is inverted relative to the
screen.** In RoyaleSim team 0 sits at low y — `tower_positions()` puts our king at y≈3 tiles and our princess
towers at y≈6.5 — while on screen our side is the *bottom* (y≈900 px). Feeding screen tiles straight into the
sim put cards in the wrong half, `check_deploy` rejected them, and the fallback cell was used for every
deploy. `to_sim()`/`to_screen()` are the only places that convert.

Legality: `check_deploy(team, slot, x, y)` returns **0 when legal**, non-zero otherwise (6 = river band,
8 = opponent's half). It is not a boolean.

Measured: `live_state.build()` 38 ms, 60 simulated ticks 0.5 ms, eight candidates ≈ 50-90 ms.

    CRA_SEARCH_CELLS=1 python -m autoplay --version v6.4 ...   # or strategy.search_cells
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "simlab"))
import royalesim

import sim as S
from . import live_state

HORIZON = int(os.environ.get("CRA_SEARCH_HORIZON", "60"))
SCREEN_W, SCREEN_H = 800.0, 1340.0
TILES_X, TILES_Y = 18.0, 32.0
_worker = None


def to_sim(px, py):
    """Screen pixels -> sim tiles (y flipped: screen bottom is our side, sim low y is our side)."""
    return (px / (SCREEN_W / TILES_X), TILES_Y - py / (SCREEN_H / TILES_Y))


def to_screen(tx, ty):
    return (int(tx * (SCREEN_W / TILES_X)), int((TILES_Y - ty) * (SCREEN_H / TILES_Y)))


def _score(blob, team, slot, x, y, horizon=HORIZON):
    global _worker
    if _worker is None:
        _worker = royalesim.Battle(card_names=None, slot_of_k=[[0, 1, 2], [0, 1, 2]])
    b = _worker
    b.load(blob)
    before = _towers(b)
    try:
        b.step([(team, slot, x, y)], 1)
    except Exception:
        return None
    b.step([], max(0, horizon - 1))
    after = _towers(b)
    mine = 0 if team == 0 else 1
    dealt = sum(before[1 - mine]) - sum(after[1 - mine])
    lost = sum(before[mine]) - sum(after[mine])
    return 3.0 * (dealt - lost) + 0.15 * _presence(b, mine)


def _towers(b):
    import json
    st = json.loads(b.state_json())
    return [p["tower_hp"] for p in st["players"]][:2]


def _presence(b, mine):
    import json
    st = json.loads(b.state_json())
    F = royalesim.ENTITY_FIELDS
    us = them = 0.0
    for e in st["entities"]:
        d = dict(zip(F, e))
        if d["card_id"] < 0:
            continue
        if d["team"] == mine:
            us += d["hp"]
        else:
            them += d["hp"]
    return us - them


def candidate_cells(state, team, card_name):
    """Candidate cells in SIM tiles, all inside our legal half."""
    out = [(4.5, 12.0), (13.5, 12.0), (6.5, 3.0), (11.5, 3.0)]
    for f in sorted(state.get("enemy_units", []), key=lambda u: -u.get("w", 0))[:3]:
        tx, ty = to_sim(f["x"], f["y"])
        out.append((tx, max(1.0, ty - 1.6)))      # stand between the threat and our king
    mine = [u for u in state.get("all_units", []) if u.get("side") == "ours"]
    if mine:
        u = max(mine, key=lambda u: u["y"])       # our deepest unit, closest to our king
        tx, ty = to_sim(u["x"], u["y"])
        out.append((tx, max(1.0, ty - 1.2)))
    return out


def refine(state, team, card_name, fallback_target):
    """Best cell for `card_name` as SCREEN pixels, or the rule's target if anything fails."""
    try:
        mine = []
        for u in state.get("all_units", []):
            if u.get("side") != "ours" or not u.get("name"):
                continue
            tx, ty = to_sim(u["x"], u["y"])
            mine.append(dict(card=u["name"], tx=tx, ty=ty, hp=None))
        foes = []
        for u in state.get("enemy_units", []):
            if not u.get("name"):
                continue
            tx, ty = to_sim(u["x"], u["y"])
            foes.append(dict(card=u["name"], tx=tx, ty=ty, hp=None))

        tower_hp = None
        ours, theirs = state.get("our_towers"), state.get("enemy_towers")
        if ours and theirs:
            def row(bars):
                hp = [4824, 3052, 3052]
                for b in bars:
                    slot = 1 if b["x"] < 400 else 2
                    hp[slot] = max(0, int(3052 * min(1.0, b["w"] / 83.0)))
                return hp
            tower_hp = [row(ours), row(theirs)]

        battle = live_state.build(mine, foes, state.get("elixir") or 0, tower_hp)
        if battle is None:
            return fallback_target
        slot = next((h["slot"] for h in state.get("hand", []) if h["name"] == card_name), None)
        if slot is None:
            return fallback_target
        blob = battle.save()
        best, best_sc = fallback_target, None
        for tx, ty in candidate_cells(state, team, card_name):
            x, y = int(tx * S.TILE), int(ty * S.TILE)
            try:
                if battle.check_deploy(team, slot, x, y) != 0:
                    continue
            except Exception:
                continue
            sc = _score(blob, team, slot, x, y)
            if sc is None:
                continue
            if best_sc is None or sc > best_sc:
                best_sc, best = sc, to_screen(tx, ty)
        return best
    except Exception:
        return fallback_target
