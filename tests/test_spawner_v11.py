"""v11.0 gives team B its own strategy: a building on a clock.

Team A (spear-giant) and team B (battle ram) now differ by strategy, not just by card list. v11.0 keeps the Ram as
the win condition and places Goblin Hut every 18 s, so the bot is never idle and the opponent has to choose between
answering the hut and answering the Ram.

These tests pin the RATE, not the win rate: a spawner that fires every frame is a bad cycle rule, and a spawner
that never fires leaves the deck with no engine at all.

Mutation check: removing the `(_t_now - _SPAWN["t"]) >= _sp_gap` guard makes the rate test fail.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import autoplay.engine as engine  # noqa: E402
from autoplay.engine import decide  # noqa: E402
from autoplay.strategy import REGISTRY  # noqa: E402


def _reset():
    for d in (engine._RECENT,):
        d.clear()
    engine._MEMT["last"] = -1e9
    engine._LASTDEPLOY["name"], engine._LASTDEPLOY["t"] = None, -1e9
    engine._RATE["log"].clear()
    engine._HOLD["start"], engine._HOLD["last"] = None, 0.0
    engine._LANE["flip"] = 0
    engine._LAST["name"], engine._LAST["t"] = None, -1e9
    engine._SPAWN["t"] = -1e9


@pytest.fixture(autouse=True)
def _clean():
    _reset()
    yield


def state(elapsed, elixir=6.0, threats=()):
    hand = [
        {"name": "Goblin Hut", "cost": 3, "slot": 1, "ready": True, "conf": 0.7, "margin": 0.5, "amb": False},
        {"name": "Battle Ram", "cost": 4, "slot": 2, "ready": True, "conf": 0.7, "margin": 0.5, "amb": False},
        {"name": "Archers", "cost": 3, "slot": 3, "ready": True, "conf": 0.7, "margin": 0.5, "amb": False},
        {"name": "Cannon", "cost": 3, "slot": 4, "ready": True, "conf": 0.7, "margin": 0.5, "amb": False},
    ]
    return {"elixir": elixir, "hand": hand, "threats": list(threats), "all_units": [],
            "elapsed": elapsed, "towers": [], "enemy_towers": [{"x": 200, "w": 83}, {"x": 600, "w": 83}],
            "our_towers": [], "enemy_units": list(threats), "new_enemy": None}


def test_spawner_fires_on_the_clock():
    _reset()
    d = decide(state(30.0), REGISTRY["11.0"])
    assert d is not None and d["reason"].startswith("SPAWN"), d and d["reason"]
    assert d["card"]["name"] == "Goblin Hut"


def test_spawner_respects_the_interval():
    _reset()
    first = decide(state(30.0), REGISTRY["11.0"])
    assert first and first["reason"].startswith("SPAWN")
    # 3 s later the hut must not be dropped again, whatever the elixir
    second = decide(state(33.0, elixir=9.0), REGISTRY["11.0"])
    assert second is None or not second["reason"].startswith("SPAWN"), second
    # after the interval it is allowed again
    third = decide(state(50.0), REGISTRY["11.0"])
    assert third is not None and third["reason"].startswith("SPAWN"), third


def test_spawner_does_not_preempt_a_defence():
    _reset()
    threat = [{"side": "enemy", "x": 300, "y": 800, "w": 90, "h": 8}]
    d = decide(state(30.0, threats=threat), REGISTRY["11.0"])
    assert d is not None and d["reason"].startswith("DEFEND"), d and d["reason"]


def test_team_a_strategy_has_no_spawner():
    assert REGISTRY["9.12"].spawner_card == ""
    d = decide(state(30.0), REGISTRY["9.12"])
    assert d is None or not d["reason"].startswith("SPAWN"), d and d["reason"]
