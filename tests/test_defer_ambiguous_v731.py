"""v7.31 keeps an ambiguous but playable Giant eligible for v7.30's minor-threat deferral.

The live v7.30 block deferred only at the opening. In mid-game states with at least 5 elixir and one
minor threat, the certainty filter removed a low-margin Giant whenever another card was confident,
so the defer branch saw no win condition. v7.31 changes only that lookup.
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


def _hand(giant_margin=0.02, giant_ready=True, giant_cost=5):
    cards = [
        ("Giant", giant_cost, giant_margin, giant_ready),
        ("Archers", 3, 0.40, True),
        ("Goblins", 2, 0.40, True),
        ("Musketeer", 4, 0.40, True),
    ]
    return [
        {"slot": i, "name": name, "cost": cost, "ready": ready,
         "conf": 0.6 if margin < 0.12 else 0.9, "margin": margin,
         "amb": margin < 0.12}
        for i, (name, cost, margin, ready) in enumerate(cards)
    ]


def _state(elixir=6.0, threat_width=20, threats_count=1, **hand_kwargs):
    threats = [
        {"side": "enemy", "x": 300 + 40 * i, "y": 800, "w": threat_width, "h": 8}
        for i in range(threats_count)
    ]
    return dict(elixir=elixir, hand=_hand(**hand_kwargs), threats=threats, all_units=threats,
                enemy_units=threats, elapsed=60.0, elixir_mult=1.0, **TOWERS)


def test_v731_changes_only_one_switch_on_v730():
    old = {k: v for k, v in vars(REGISTRY["7.30"]).items() if not k.startswith("_")}
    new = {k: v for k, v in vars(REGISTRY["7.31"]).items() if not k.startswith("_")}
    changed = {k for k in old if old[k] != new[k]}
    assert changed == {"version", "name", "notes", "defer_accepts_ambiguous_wincon"}, changed
    assert REGISTRY["7.30"].defer_accepts_ambiguous_wincon is False
    assert REGISTRY["7.31"].defer_accepts_ambiguous_wincon is True


def test_v730_drops_ambiguous_giant_while_v731_banks_at_six_elixir():
    _reset()
    old = decide(_state(elixir=6.0, giant_margin=0.02), REGISTRY["7.30"])
    _reset()
    new = decide(_state(elixir=6.0, giant_margin=0.02), REGISTRY["7.31"])
    assert old is not None and old["reason"].startswith("DEFEND"), old
    assert new is None, new


def test_v731_replay_banks_ambiguous_giant_to_a_midgame_supported_push():
    _reset()
    elixir = 6.0
    pushed_at = None
    for tick in range(10 * 4):
        elapsed = 60.0 + tick / 4.0
        decision = decide(_state(elixir=elixir, giant_margin=0.02), REGISTRY["7.31"])
        if decision:
            pushed_at = elapsed
            assert decision["reason"].startswith("PUSH Giant"), decision
            assert "after deferring minor defence" in decision["reason"], decision
            assert decision["target"] == REGISTRY["7.31"].giant_target
            break
        elixir = min(10.0, elixir + 0.25 / 2.8)
    assert pushed_at is not None
    assert 68.0 <= pushed_at <= 70.0, pushed_at


def test_v731_still_defends_two_threats():
    _reset()
    decision = decide(
        _state(elixir=9.0, threats_count=2, threat_width=18, giant_margin=0.02),
        REGISTRY["7.31"],
    )
    assert decision is not None and decision["reason"].startswith("DEFEND"), decision


def test_v731_still_defends_a_major_threat():
    _reset()
    decision = decide(
        _state(elixir=9.0, threat_width=50, giant_margin=0.02),
        REGISTRY["7.31"],
    )
    assert decision is not None and decision["reason"].startswith("DEFEND"), decision


def test_v731_does_not_use_an_unready_or_unaffordable_giant():
    _reset()
    unready = decide(
        _state(elixir=9.0, giant_margin=0.02, giant_ready=False),
        REGISTRY["7.31"],
    )
    assert unready is not None and unready["reason"].startswith("DEFEND"), unready
    _reset()
    poor = decide(_state(elixir=4.9, giant_margin=0.02), REGISTRY["7.31"])
    assert poor is not None and poor["reason"].startswith("DEFEND"), poor
