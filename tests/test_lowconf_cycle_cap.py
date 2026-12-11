"""LOW-CONF CYCLE must obey the same depth cap as CYCLE.

v9.11 capped cycle depth at y=600 (the bridge) so a cheap card would at least counter-push. The cap was applied at
`reason.startswith("CYCLE")`, so every `LOW-CONF CYCLE ...` decision - which starts with "LOW-CONF" - kept its
original target of y=900, the back wall.

Measured on the 21-match block: **179 of 195 deploys were LOW-CONF CYCLE at a 900 median** - about a third of all
elixir spent where the card arrives after the fight is over.

Mutation check: changing the condition back to `reason.startswith("CYCLE")` makes this test fail.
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
    engine._LOWCONF["slot"], engine._LOWCONF["t"] = None, -1e9


@pytest.fixture(autouse=True)
def _clean():
    _reset()
    yield


def state_low_conf(elixir=6.0):
    """A hand the reader cannot name: every slot below the ambiguity bar, which is what produces LOW-CONF CYCLE."""
    hand = [{"name": f"Card{i}", "cost": 3, "slot": i, "ready": True, "conf": 0.2, "margin": 0.05, "amb": True}
            for i in (1, 2, 3, 4)]
    return {"elixir": elixir, "hand": hand, "threats": [], "all_units": [], "elapsed": 60.0, "towers": [],
            "enemy_towers": [{"x": 200, "w": 1400}, {"x": 600, "w": 1400}], "our_towers": [],
            "enemy_units": [], "new_enemy": None}


def test_low_conf_cycle_lands_at_the_cap_not_the_back_wall():
    _reset()
    d = decide(state_low_conf(), REGISTRY["9.12"])
    assert d is not None, "expected a decision"
    assert "CYCLE" in d["reason"], d["reason"]
    y = d["target"][1]
    cap = REGISTRY["9.12"].cycle_max_y
    assert y <= cap, f"{d['reason']} placed at y={y}, beyond the {cap} cap"
    assert y < 850, f"still at the back wall: y={y}"


def test_the_cap_only_applies_to_cycle_like_reasons():
    """A defence must still land where the threat is - the cap must not touch it."""
    _reset()
    threat = [{"side": "enemy", "x": 300, "y": 800, "w": 60, "h": 8}]
    st = state_low_conf()
    st["threats"] = threat
    st["enemy_units"] = threat
    d = decide(st, REGISTRY["9.12"])
    assert d is not None and d["reason"].startswith("DEFEND"), d and d["reason"]
    assert d["target"][1] >= 640, d["target"]
