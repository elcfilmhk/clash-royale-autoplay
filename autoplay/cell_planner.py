"""Cell planner: the rules choose the card, the simulator chooses where to put it.

Why: the live policy's placements are fixed constants (cycle at (6,4.2), defend at the threat's x + 1.1).
The rollout search measured 86.7% against real replay opponents while the fixed-cell cycle policy measured
66.7%, and the only difference is that search scores each placement by what happens next.

Cost, measured: `live_state.build()` 38 ms, 60 simulated ticks 0.5 ms. Eight candidate cells per decision
are ~50-90 ms, inside a 1 s decision budget on this Mac.

    CRA_SEARCH_CELLS=1 python -m autoplay --version v6.3 ...   # opt-in, falls back to the rule cell
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "simlab"))
import royalesim

import sim as S
from . import live_state

HORIZON = int(os.environ.get("CRA_SEARCH_HORIZON", "60"))
_worker = None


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
    """Where this card could go, from the live state."""
    mine = [u for u in state.get("all_units", []) if u.get("side") == "ours"]
    foes = [u for u in state.get("enemy_units", [])]
    back_y = 4.5 if team == 0 else 27.5
    bridge_y = 15.0 if team == 0 else 17.0
    out = [(6.0, back_y), (12.0, back_y), (6.5, bridge_y), (11.5, bridge_y)]
    for f in sorted(foes, key=lambda u: -u.get("hp", 0))[:3]:
        tx, ty = f["x"] / 44.0, f["y"] / 42.0          # px -> tiles (800/18, 1340/32)
        out.append((tx, ty + (1.2 if team == 0 else -1.2)))
    lead = [u for u in mine if (u["y"] < 670 if team == 0 else u["y"] > 670)]
    if lead:
        u = lead[0]
        out.append((u["x"] / 44.0, u["y"] / 42.0 + (-1.2 if team == 0 else 1.2)))
    return out


def refine(state, team, card_name, fallback_target):
    """Return the best cell for `card_name`, or the rule's cell if anything fails."""
    try:
        mine = [dict(card=u.get("name"), tx=u["x"] / 44.0, ty=u["y"] / 42.0, hp=None)
                for u in state.get("all_units", []) if u.get("side") == "ours" and u.get("name")]
        foes = [dict(card=u.get("name"), tx=u["x"] / 44.0, ty=u["y"] / 42.0, hp=None)
                for u in state.get("enemy_units", []) if u.get("name")]
        towers = state.get("our_towers"), state.get("enemy_towers")
        tower_hp = None
        if towers[0] is not None and towers[1] is not None:
            def row(bars, king):
                w = {1: 3052, 2: 3052, 0: 4824}
                hp = [king, 3052, 3052]
                for b in bars:
                    slot = 1 if b["x"] < 400 else 2
                    hp[slot] = max(0, int(w.get(slot, 3052) * min(1.0, b["w"] / 83.0)))
                return hp
            tower_hp = [row(towers[0], 4824), row(towers[1], 4824)]
        battle = live_state.build(mine, foes, state.get("elixir") or 0, tower_hp)
        if battle is None:
            return fallback_target
        slot = [h["name"] for h in state.get("hand", [])].index(card_name)
        blob = battle.save()
        best, best_sc = fallback_target, None
        for tx, ty in candidate_cells(state, team, card_name):
            x, y = int(tx * S.TILE), int(ty * S.TILE)
            try:
                ok = battle.check_deploy(team, slot, x, y)
            except Exception:
                ok = False
            if not ok:
                continue
            sc = _score(blob, team, slot, x, y)
            if sc is None:
                continue
            if best_sc is None or sc > best_sc:
                best_sc, best = sc, (tx, ty)
        return best
    except Exception:
        return fallback_target
