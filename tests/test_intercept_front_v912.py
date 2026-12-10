"""v9.12 puts the defender in FRONT of the push instead of behind it.

Measured on the 2026-12-10 blocks: the threats DEFEND answered sat around y=805, and the defender landed at
median y=845 - between the push and our own tower. So the unit only engages after the push has already reached
the tower, which is exactly what the local VLM described in 10 of 10 loss clips ("no player units near the enemy
push", "places units in the bottom third").

Detection (OUR_HALF_Y=700) is deliberately untouched: this changes WHERE the defender lands, not how often the
bot defends. v9.5 already tested "defend more" and it lost 3W-7L.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import autoplay.engine as engine  # noqa: E402
from autoplay.engine import decide  # noqa: E402
from autoplay.strategy import REGISTRY  # noqa: E402


def _reset():
    engine._RECENT.clear()
    engine._MEMT["last"] = -1e9
    engine._LASTDEPLOY["name"], engine._LASTDEPLOY["t"] = None, -1e9
    engine._RATE["log"].clear()
    engine._HOLD["start"], engine._HOLD["last"] = None, 0.0
    engine._LANE["flip"] = 0
    engine._LAST["name"], engine._LAST["t"] = None, -1e9


@pytest.fixture(autouse=True)
def _clean():
    _reset()
    yield


def state(threat_y=805, elixir=6.0):
    hand = [
        {"name": "Knight", "cost": 3, "slot": 0, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Minions", "cost": 3, "slot": 1, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Archers", "cost": 3, "slot": 2, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Musketeer", "cost": 4, "slot": 3, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
    ]
    threat = [{"side": "enemy", "x": 300, "y": threat_y, "w": 60, "h": 8}]
    return {"elixir": elixir, "hand": hand, "threats": threat, "all_units": [],
            "elapsed": 60.0, "towers": [], "enemy_towers": [{"x": 200, "w": 1400}, {"x": 600, "w": 1400}],
            "our_towers": [], "enemy_units": threat, "new_enemy": None}


def defend(version, threat_y=805):
    _reset()
    return decide(state(threat_y=threat_y), REGISTRY[version])


def test_v912_lands_in_front_of_the_threat():
    d = defend("9.12")
    assert d is not None and d["reason"].startswith("DEFEND"), d
    y = d["target"][1]
    assert y < 805, f"defender landed behind the threat: y={y}"
    assert y >= 640, f"defender placed too far forward: y={y}"


def test_v911_lands_behind_the_threat_so_the_arms_differ():
    d = defend("9.11")
    assert d is not None and d["reason"].startswith("DEFEND"), d
    y = d["target"][1]
    assert y > 805, f"v9.11 should be unchanged (behind the threat), got y={y}"


def test_front_offset_scales_with_the_threat():
    """A threat further up the field must be met further up, not at a constant."""
    near = defend("9.12", threat_y=740)
    far = defend("9.12", threat_y=860)
    assert near["target"][1] < far["target"][1], (near["target"], far["target"])
