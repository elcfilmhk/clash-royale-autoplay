"""v9.11 tests both suggestions from the 2026-12-10 VLM review in one arm.

B: CYCLE landed at y=781 for 248 deploys per block - the back of our half, where a card neither defends nor
   pressures. Capped at 600 so it walks to the bridge.
C: the bot spent 112-125% of generated elixir, so when a threat arrived there was nothing left to pay for a
   defence. The cycle floor is raised to 5.0 so one card is always affordable.

Bundled on request, which means a win-rate change cannot be attributed to B or C individually. These tests pin
the mechanism, not the outcome.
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


def state(elixir, elapsed=60.0, threats=(), mult=1.0):
    hand = [
        {"name": "Spear Goblins", "cost": 2, "slot": 0, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Knight", "cost": 3, "slot": 1, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Archers", "cost": 3, "slot": 2, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Fireball", "cost": 4, "slot": 3, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
    ]
    return {"elixir": elixir, "hand": hand, "threats": list(threats), "all_units": [], "elixir_mult": mult,
            "elapsed": elapsed, "towers": [], "enemy_towers": [{"x": 200, "w": 1400}, {"x": 600, "w": 1400}],
            "our_towers": [], "enemy_units": list(threats), "new_enemy": None}


def decide_v(version, **kw):
    _reset()
    return decide(state(**kw), REGISTRY[version])


def test_cycle_lands_at_the_bridge_not_the_back():
    d = decide_v("9.11", elixir=9.6)
    assert d is not None and "CYCLE" in d["reason"], d
    assert d["target"][1] <= 600, f"cycle still at the back: y={d['target'][1]}"


def test_v910_cycles_deeper_so_the_arm_actually_differs():
    d = decide_v("9.10", elixir=9.6)
    assert d is not None and "CYCLE" in d["reason"], d
    assert d["target"][1] > 600, f"v9.10 should be unchanged at y~781, got {d['target'][1]}"


def test_reserve_stops_the_cycle_below_five_elixir_in_double_elixir():
    """cycle_at 9.5 halves to 4.75 in 2x, which is where a sub-5 cycle actually happens. The reserve's only
    reach is double/triple elixir - in 1x the bot already waits for 9.5, so this is not a general fix for
    overspending (DEFEND/SUPPORT do that). Pinned here so the limitation is visible."""
    d = decide_v("9.11", elixir=4.9, mult=2.0)
    assert d is None or "CYCLE" not in d["reason"], f"cycled below the reserve: {d}"
    ok = decide_v("9.11", elixir=5.2, mult=2.0)
    assert ok is not None and "CYCLE" in ok["reason"], ok


def test_reserve_does_not_block_a_defence():
    threat = {"side": "enemy", "x": 300, "y": 800, "w": 90, "h": 8}
    d = decide_v("9.11", elixir=4.5, threats=[threat])
    assert d is not None, "a live threat at 4.5 elixir must still be answered"
    assert "DEFEND" in d["reason"], d["reason"]


def test_v910_still_cycles_at_the_same_low_elixir():
    """The reserve must be off in v9.10, otherwise the arms are not comparable."""
    d = decide_v("9.10", elixir=4.9, mult=2.0)
    assert d is not None and "CYCLE" in d["reason"], d
