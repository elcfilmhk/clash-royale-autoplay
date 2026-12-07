"""Acceptance checks for the shared live/sim observation contract.

Run without a tablet:

    python tools/test_contract.py
"""
from __future__ import annotations

import json
import os
import random
import sys
from dataclasses import asdict, replace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for path in (ROOT, os.path.join(ROOT, "simlab")):
    if path not in sys.path:
        sys.path.insert(0, path)

import sim as S  # noqa: E402
import runner as R  # noqa: E402
import search_policy  # noqa: E402
import search_core  # noqa: E402
from cr.contract import ARENA_H, ARENA_W, Action, screen_to_tile, tile_to_screen  # noqa: E402
from cr.env import SimEnv, observation_from_senses  # noqa: E402

FAILED: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    if not ok:
        FAILED.append(name)


def _screen_unit(raw: dict, team: int) -> dict:
    px, py = tile_to_screen(raw["tx"], raw["ty"])
    return {
        "name": raw["card"],
        "x": px,
        "y": py,
        "side": "ours" if raw["team"] == team else "enemy",
    }


def _senses_from_sim(state: dict, team: int = 0) -> dict:
    me = state["players"][team]
    ours = [u for u in state["units"] if u["team"] == team and u.get("kind") in ("TROOP", "BUILDING")]
    foes = [u for u in state["units"] if u["team"] != team and u.get("kind") in ("TROOP", "BUILDING")]
    all_units = [_screen_unit(u, team) for u in ours + foes]
    enemy_units = [_screen_unit(u, team) for u in foes]

    def bars(units: list[dict], side_team: int) -> list[dict]:
        out = []
        for u in units:
            if u.get("tower_slot", -1) < 0:
                continue
            slot = int(u["tower_slot"])
            out.append({
                "slot": slot,
                "x": 215 if slot == 1 else 610 if slot == 2 else 400,
                "y": 838 if side_team == team else 180,
                "w": 83.0 * float(u["hp"]) / max(1.0, float(u["max_hp"])),
            })
        return out

    tower_units = [u for u in state["units"] if u.get("tower_slot", -1) >= 0]
    return {
        "elixir": me["elixir"],
        "hand": [dict(h, slot=i + 1, ready=True) for i, h in enumerate(me["hand"])],
        "all_units": all_units,
        "enemy_units": enemy_units,
        "our_towers": bars([u for u in tower_units if u["team"] == team], team),
        "enemy_towers": bars([u for u in tower_units if u["team"] != team], team),
    }


def test_round_trip() -> None:
    worst = 0.0
    for tx in range(ARENA_W + 1):
        for ty in range(ARENA_H + 1):
            px, py = tile_to_screen(float(tx), float(ty))
            back_x, back_y = screen_to_tile(px, py)
            worst = max(worst, abs(back_x - tx), abs(back_y - ty))
    check("screen/tile round trip is exact", worst <= 1e-9, f"worst={worst:.3g}")


def test_schema_parity() -> None:
    mismatches = []
    frame = 0
    for team in (0, 1):
        env = SimEnv(team=team, seed=11, degrade="live", opponent_deck=S.OWNED_DECK)
        for _ in range(100):
            sim_obs = env.observe(degrade="live")
            state = env.game.state()
            senses = _senses_from_sim(state, env.team)
            live_obs = observation_from_senses(
                senses,
                enemy_units=senses["enemy_units"],
                team=env.team,
                tick=state["tick"],
                foe_deck_seen=sim_obs.foe_deck_seen,
            )
            expected = replace(sim_obs, source="live")
            if expected != live_obs:
                mismatches.append((frame, expected, live_obs))
                break
            frame += 1
            env.step(None, ticks=7)
        if mismatches:
            break
    check("live and sim produce the same Obs under degrade=live", not mismatches,
          "" if not mismatches else f"first mismatch at frame {mismatches[0][0]}")


def test_no_fabrication() -> None:
    env = SimEnv(seed=3, degrade="live")
    env.step(None, ticks=100)
    state = env.game.state()
    senses = _senses_from_sim(state, env.team)
    obs = observation_from_senses(
        senses,
        enemy_units=senses["enemy_units"],
        team=env.team,
        tick=state["tick"],
    )
    unknown_units = all(u.hp is None and u.max_hp is None and u.flying is None for u in obs.units)
    check("live unknown information stays unknown",
          unknown_units and obs.foe_elixir is None and obs.foe_hand is None)
    check("live sensor confidence is explicit",
          obs.quality.get("foe_elixir") == 0.0 and obs.quality.get("foe_hand") == 0.0
          and obs.quality.get("units", 1.0) < 1.0)


def test_non_battle_frame_does_not_publish_a_hand() -> None:
    obs = observation_from_senses({
        "elixir": None,
        "hand": [
            {"slot": 1, "name": "Mini P.E.K.K.A", "cost": 4, "conf": 0.24, "amb": True, "ready": False},
            {"slot": 2, "name": "Archers", "cost": 3, "conf": 0.18, "amb": True, "ready": False},
            {"slot": 3, "name": "Minions", "cost": 3, "conf": 0.36, "amb": True, "ready": False},
            {"slot": 4, "name": "Giant", "cost": 5, "conf": 0.22, "amb": True, "ready": True},
        ],
        "all_units": [],
        "enemy_units": [],
        "our_towers": [{"slot": 1, "x": 200, "w": 83}, {"slot": 2, "x": 600, "w": 83}],
        "enemy_towers": [],
    })
    check("non-battle frames do not publish phantom hands",
          obs.my_hand == () and obs.my_elixir is None and obs.quality.get("battle") == 0.0)


def test_legality_parity() -> None:
    env = SimEnv(seed=5, degrade="live")
    env.step(None, ticks=100)
    v = R.View(env.game, env.team)
    candidate_plays = search_policy.candidates(v, env.team, 10.0)
    points = tuple((tx, ty) for _, tx, ty in candidate_plays)
    actions = set(env.legal_actions(points))
    hand = [h["name"] for h in env.game.state()["players"][env.team]["hand"]]

    expected = set()
    for card, tx, ty in candidate_plays:
        if card not in hand:
            continue
        slot = hand.index(card)
        x, y = int(tx * S.TILE), int(ty * S.TILE)
        if int(env.game.b.check_deploy(env.team, slot, x, y)) == 0:
            expected.add(Action(slot=slot, tx=tx, ty=ty))
    check("legal_actions contains every legal search candidate", expected <= actions,
          f"actions={len(actions)} expected={len(expected)}")

    subset = True
    for action in actions:
        x, y = int(action.tx * S.TILE), int(action.ty * S.TILE)
        subset = subset and int(env.game.b.check_deploy(env.team, action.slot, x, y)) == 0
    check("every returned action is accepted by check_deploy", subset, f"n={len(actions)}")

    all_actions = set(env.legal_actions())
    state = env.game.state()
    me = state["players"][env.team]
    rng = random.Random(9)
    legality_mismatches = []
    for _ in range(1000):
        slot = rng.randrange(4)
        tx = float(rng.randrange(1, 18))
        ty = float(rng.randrange(1, 32))
        x, y = int(tx * S.TILE), int(ty * S.TILE)
        legal = int(env.game.b.check_deploy(env.team, slot, x, y)) == 0
        affordable = me["hand"][slot]["cost"] <= me["elixir"] + 1e-9
        expected_action = Action(slot=slot, tx=tx, ty=ty)
        if (legal and affordable) != (expected_action in all_actions):
            legality_mismatches.append((slot, tx, ty, legal, affordable))
    check("1,000 random slot/tile pairs agree with legal_actions", not legality_mismatches,
          "" if not legality_mismatches else str(legality_mismatches[0]))


def _trace(env: SimEnv) -> list[str]:
    out = []
    for i in range(300):
        if i == 100:
            legal = env.legal_actions()
            action = legal[0] if legal else None
            obs, _, _, _ = env.step(action)
        else:
            obs, _, _, _ = env.step(None)
        out.append(json.dumps(asdict(obs), sort_keys=True))
    return out


def test_determinism() -> None:
    left = SimEnv(seed=17, degrade="live")
    right = SimEnv(seed=17, degrade="live")
    check("same seed and actions produce byte-identical Obs traces",
          _trace(left) == _trace(right))


def test_old_path_imports() -> None:
    import autoplay.engine  # noqa: F401
    import autoplay.cell_planner  # noqa: F401
    import autoplay.live_state  # noqa: F401
    import simlab.search_policy as sp

    check("old live and sim paths still import", True)
    check("sim search remains on the shared score", issubclass(sp.Roller, search_core.Roller))


TEST_FUNCTIONS = [
    test_round_trip,
    test_schema_parity,
    test_no_fabrication,
    test_non_battle_frame_does_not_publish_a_hand,
    test_legality_parity,
    test_determinism,
    test_old_path_imports,
]


def run_all() -> int:
    FAILED.clear()
    for test in TEST_FUNCTIONS:
        test()
    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed: {', '.join(FAILED)}")
        return 1
    print("all contract checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_all())
