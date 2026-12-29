"""v7.32 latches a minor-threat bank until PUSH even when the threat is transient."""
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
    engine._DEFER_BANK["start"], engine._DEFER_BANK["last"] = None, -1e9
    engine._LANE["flip"] = 0
    engine._LAST["name"], engine._LAST["t"] = None, -1e9
    engine._LOWCONF["slot"], engine._LOWCONF["t"] = None, -1e9


@pytest.fixture(autouse=True)
def _clean_engine():
    _reset()
    yield
    _reset()


def _state(elixir, elapsed, threat_count=1, threat_width=20):
    hand = [
        {"slot": 0, "name": "Giant", "cost": 5, "ready": True,
         "conf": 0.5, "margin": 0.02, "amb": True},
        {"slot": 1, "name": "Archers", "cost": 3, "ready": True,
         "conf": 0.9, "margin": 0.40, "amb": False},
        {"slot": 2, "name": "Goblins", "cost": 2, "ready": True,
         "conf": 0.9, "margin": 0.40, "amb": False},
        {"slot": 3, "name": "Musketeer", "cost": 4, "ready": True,
         "conf": 0.9, "margin": 0.40, "amb": False},
    ]
    threats = [
        {"side": "enemy", "x": 300 + 40 * i, "y": 800, "w": threat_width, "h": 8}
        for i in range(threat_count)
    ]
    return dict(elixir=elixir, hand=hand, threats=threats, all_units=threats,
                enemy_units=threats, elapsed=elapsed, elixir_mult=1.0, **TOWERS)


def test_v732_changes_only_the_latched_bank_budget_on_v731():
    old = {k: v for k, v in vars(REGISTRY["7.31"]).items() if not k.startswith("_")}
    new = {k: v for k, v in vars(REGISTRY["7.32"]).items() if not k.startswith("_")}
    changed = {k for k in old if old[k] != new[k]}
    assert changed == {"version", "name", "notes", "defer_hold_budget"}, changed
    assert REGISTRY["7.31"].defer_hold_budget == 0.0
    assert REGISTRY["7.32"].defer_hold_budget == 14.0


def test_v731_banks_once_then_cycles_when_the_minor_threat_vanishes():
    _reset()
    first = decide(_state(elixir=6.0, elapsed=60.0), REGISTRY["7.31"])
    assert first is None
    second = decide(_state(elixir=6.1, elapsed=60.25, threat_count=0), REGISTRY["7.31"])
    assert second is not None and second["reason"].startswith("CYCLE"), second


def test_v732_remembers_the_bank_after_the_minor_threat_vanishes():
    _reset()
    first = decide(_state(elixir=6.0, elapsed=60.0), REGISTRY["7.32"])
    assert first is None
    assert engine._DEFER_BANK["start"] == 60.0
    second = decide(_state(elixir=6.1, elapsed=60.25, threat_count=0), REGISTRY["7.32"])
    assert second is None
    assert engine._DEFER_BANK["start"] == 60.0


def test_v732_replay_emits_midgame_push_after_transient_minor_threat():
    _reset()
    elixir = 6.0
    pushed_at = None
    for tick in range(10 * 4):
        elapsed = 60.0 + tick / 4.0
        threats = 1 if tick == 0 else 0
        decision = decide(_state(elixir=elixir, elapsed=elapsed, threat_count=threats), REGISTRY["7.32"])
        if decision:
            pushed_at = elapsed
            assert decision["reason"].startswith("PUSH Giant"), decision
            assert "after deferring minor defence" in decision["reason"], decision
            assert decision["card"]["name"] == "Giant"
            assert engine._DEFER_BANK["start"] is None
            break
        elixir = min(10.0, elixir + 0.25 / 2.8)
    assert pushed_at is not None
    assert 68.0 <= pushed_at <= 70.0, pushed_at


def test_v732_cancels_latched_bank_and_defends_two_threats():
    _reset()
    assert decide(_state(elixir=6.0, elapsed=60.0), REGISTRY["7.32"]) is None
    decision = decide(
        _state(elixir=6.3, elapsed=61.0, threat_count=2, threat_width=18),
        REGISTRY["7.32"],
    )
    assert decision is not None and decision["reason"].startswith("DEFEND"), decision
    assert engine._DEFER_BANK["start"] is None


def test_v732_cancels_latched_bank_and_defends_a_major_threat():
    _reset()
    assert decide(_state(elixir=6.0, elapsed=60.0), REGISTRY["7.32"]) is None
    decision = decide(
        _state(elixir=6.3, elapsed=61.0, threat_count=1, threat_width=50),
        REGISTRY["7.32"],
    )
    assert decision is not None and decision["reason"].startswith("DEFEND"), decision
    assert engine._DEFER_BANK["start"] is None
