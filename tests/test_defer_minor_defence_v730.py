"""v7.30 defers one minor threat so v7.28 can reach its supported Giant push.

v7.29 showed that raising cycle_at removes cycles but does not overcome DEFEND-first priority.
v7.30 leaves the cycle knobs alone and changes only the v7.28 decision order for one narrow case:
when Giant is affordable and in hand, bank rather than defend a single minor threat, then PUSH
before DEFEND once the ordinary 9-elixir/support gates are ready.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import autoplay.engine as engine  # noqa: E402
from autoplay.engine import decide  # noqa: E402
from autoplay.strategy import REGISTRY  # noqa: E402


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


def _state(elixir, threat_width=20, threats_count=1, giant=True, elapsed=60.0):
    cards = [("Archers", 3), ("Goblins", 2)]
    if giant:
        cards.insert(0, ("Giant", 5))
    else:
        cards.append(("Spear Goblins", 2))
    cards.append(("Musketeer", 4))
    threats = [
        {"side": "enemy", "x": 300 + 40 * i, "y": 800, "w": threat_width, "h": 8}
        for i in range(threats_count)
    ]
    return dict(elixir=elixir, hand=_hand(cards), threats=threats, all_units=threats,
                enemy_units=threats, elapsed=elapsed, elixir_mult=1.0, **TOWERS)


def test_v730_changes_only_one_switch_on_v728():
    old = {k: v for k, v in vars(REGISTRY["7.28"]).items() if not k.startswith("_")}
    new = {k: v for k, v in vars(REGISTRY["7.30"]).items() if not k.startswith("_")}
    changed = {k for k in old if old[k] != new[k]}
    assert changed == {"version", "name", "notes", "defer_defence_for_push"}, changed
    assert REGISTRY["7.28"].defer_defence_for_push is False
    assert REGISTRY["7.30"].defer_defence_for_push is True


def test_v728_defends_the_minor_threat_that_v730_banks_through():
    _reset()
    old = decide(_state(elixir=6.0), REGISTRY["7.28"])
    _reset()
    new = decide(_state(elixir=6.0), REGISTRY["7.30"])
    assert old is not None and old["reason"].startswith("DEFEND"), old
    assert new is None, new


def test_v730_replay_banks_eight_seconds_and_emits_a_midgame_supported_push():
    _reset()
    elixir = 6.0
    pushed_at = None
    for tick in range(10 * 4):
        elapsed = 60.0 + tick / 4.0
        state = _state(elixir=elixir, elapsed=elapsed)
        decision = decide(state, REGISTRY["7.30"])
        if decision:
            pushed_at = elapsed
            assert decision["reason"].startswith("PUSH Giant"), decision
            assert "after deferring minor defence" in decision["reason"], decision
            assert decision["target"] == REGISTRY["7.30"].giant_target
            break
        elixir = min(10.0, elixir + 0.25 / 2.8)
    assert pushed_at is not None
    assert 68.0 <= pushed_at <= 70.0, pushed_at


def test_v730_still_defends_a_major_threat():
    _reset()
    decision = decide(_state(elixir=9.0, threat_width=50), REGISTRY["7.30"])
    assert decision is not None and decision["reason"].startswith("DEFEND"), decision


def test_v730_still_defends_when_two_threats_fail_the_push_gate():
    _reset()
    decision = decide(_state(elixir=9.0, threat_width=18, threats_count=2), REGISTRY["7.30"])
    assert decision is not None and decision["reason"].startswith("DEFEND"), decision


def test_v730_still_defends_without_the_win_condition_in_hand():
    _reset()
    decision = decide(_state(elixir=6.0, giant=False), REGISTRY["7.30"])
    assert decision is not None and decision["reason"].startswith("DEFEND"), decision
