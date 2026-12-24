"""v7.29 isolates the cycle/hold elixir contradiction that starves post-opening PUSH.

The live v7.27 strategy cycles at 3-5.5 elixir at 1x, while its win-condition hold only opens at
6.5. A deterministic replay against the real engine therefore produces one opening PUSH and none
after 25 seconds. v7.29 changes one field, cycle_at 3.0 -> 8.0, so the same hold can bridge the
last elixir needed by the 9.0 Giant gate.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import autoplay.engine as engine  # noqa: E402
from autoplay.engine import decide  # noqa: E402
from autoplay.strategy import REGISTRY  # noqa: E402


DECK = [
    ("Giant", 5), ("Musketeer", 4), ("Archers", 3), ("Minions", 3),
    ("Spear Goblins", 2), ("Goblins", 2), ("Mini P.E.K.K.A", 4), ("Fireball", 4),
]
TOWERS = {
    "enemy_towers": [{"side": "enemy", "x": 216, "y": 176, "w": 83},
                     {"side": "enemy", "x": 610, "y": 175, "w": 83}],
    "our_towers": [{"side": "ours", "x": 216, "y": 838, "w": 83},
                   {"side": "ours", "x": 610, "y": 838, "w": 83}],
    "towers": [],
}


def _reset():
    engine._RECENT.clear()
    engine._MEMT["last"] = -1e9
    engine._LASTDEPLOY["name"], engine._LASTDEPLOY["t"] = None, -1e9
    engine._RATE["log"].clear()
    engine._HOLD["start"], engine._HOLD["last"] = None, 0.0
    engine._LANE["flip"] = 0
    engine._LAST["name"], engine._LAST["t"] = None, -1e9
    engine._LOWCONF["slot"], engine._LOWCONF["t"] = None, -1e9


@pytest.fixture(autouse=True)
def _clean_engine():
    _reset()
    yield
    _reset()


def _hand(cards):
    return [{"slot": i, "name": name, "cost": cost, "ready": True,
             "conf": 0.9, "margin": 0.4, "amb": False}
            for i, (name, cost) in enumerate(cards)]


def _replay(strategy, seconds=180):
    """Replay the real decision function with the real eight-card hand rotation at 1x."""
    _reset()
    hand = list(DECK[:4])
    draw_queue = list(DECK[4:])
    elixir = 10.0
    decisions = []
    for tick in range(seconds * 4):
        elapsed = tick / 4.0
        state = dict(elixir=elixir, hand=_hand(hand), enemy_units=[], threats=[], all_units=[],
                     elapsed=elapsed, elixir_mult=1.0, **TOWERS)
        decision = decide(state, strategy)
        if decision:
            decisions.append((elapsed, decision["reason"].split()[0], decision["card"]["name"]))
            played = decision["card"]["slot"]
            elixir -= float(decision["card"]["cost"])
            spent = hand[played]
            hand[played] = draw_queue.pop(0)
            draw_queue.append(spent)
        elixir = min(10.0, elixir + 0.25 / 2.8)
    return decisions


def test_v729_changes_only_cycle_at_on_the_live_base():
    old = {k: v for k, v in vars(REGISTRY["7.27"]).items() if not k.startswith("_")}
    new = {k: v for k, v in vars(REGISTRY["7.29"]).items() if not k.startswith("_")}
    changed = {k for k in old if old[k] != new[k]}
    assert changed == {"version", "name", "notes", "cycle_at"}, changed
    assert REGISTRY["7.27"].cycle_at == 3.0
    assert REGISTRY["7.29"].cycle_at == 8.0


def test_v727_control_pushes_only_in_the_opening():
    pushes = [(t, card) for t, kind, card in _replay(REGISTRY["7.27"]) if kind == "PUSH"]
    assert pushes == [(0.0, "Giant")], pushes


def test_v729_restores_a_win_condition_push_after_the_opening():
    decisions = _replay(REGISTRY["7.29"])
    pushes = [(t, card) for t, kind, card in decisions if kind == "PUSH"]
    assert pushes and pushes[0] == (0.0, "Giant"), pushes
    assert any(t >= 25.0 and card == "Giant" for t, card in pushes), pushes
    assert len([d for d in decisions if d[1] == "DEFEND"]) == 0


def test_v729_does_not_change_the_opening_cycle_threshold():
    cards = [("Spear Goblins", 2), ("Goblins", 2), ("Giant", 5), ("Fireball", 4)]
    state = dict(elixir=3.0, hand=_hand(cards), enemy_units=[], threats=[], all_units=[],
                 elapsed=10.0, elixir_mult=1.0, **TOWERS)
    _reset()
    old = decide(state, REGISTRY["7.27"])
    _reset()
    new = decide(state, REGISTRY["7.29"])
    assert old is not None and new is not None
    assert old["reason"] == new["reason"]
    assert old["card"]["name"] == new["card"]["name"]
    assert old["target"] == new["target"]


def test_v729_defence_still_has_priority_over_the_bank():
    threat = {"side": "enemy", "x": 300, "y": 800, "w": 22, "h": 8}
    cards = [("Giant", 5), ("Archers", 3), ("Goblins", 2), ("Musketeer", 4)]
    state = dict(elixir=9.0, hand=_hand(cards), enemy_units=[threat], threats=[threat],
                 all_units=[threat], elapsed=60.0, elixir_mult=1.0, **TOWERS)
    _reset()
    decision = decide(state, REGISTRY["7.29"])
    assert decision is not None and decision["reason"].startswith("DEFEND"), decision
