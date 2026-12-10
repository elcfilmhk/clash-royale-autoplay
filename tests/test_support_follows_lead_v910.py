"""v9.10 makes SUPPORT follow the lead unit instead of a constant y=700.

The 2026-12-10 block (v9.8, 49 matches) fired SUPPORT 333 times and EVERY single target was y=700 - the fallback
branch was a constant, so the card landed 80-180 px behind whatever it was meant to help and arrived after the
tank had died. A local VLM reading 8 loss clips independently described the same failure ("attacks arrive alone
or in small unsupported groups"), which is why it is worth a block of its own.

These tests pin the mechanism, not the win rate.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import autoplay.engine as engine  # noqa: E402
from autoplay.engine import decide  # noqa: E402
from autoplay.strategy import REGISTRY  # noqa: E402


@pytest.fixture(autouse=True)
def _clean_engine():
    """decide() carries module-level memory between calls; without this the second test sees the first one's
    recent deploys and returns None."""
    _reset()
    yield


def make_state(lead_y, elixir=6.0):
    hand = [
        {"name": "Musketeer", "cost": 4, "slot": 0, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Knight", "cost": 3, "slot": 1, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Archers", "cost": 3, "slot": 2, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Fireball", "cost": 4, "slot": 3, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
    ]
    ours = [{"side": "ours", "x": 300, "y": lead_y, "w": 30, "h": 8}]
    return {"elixir": elixir, "hand": hand, "threats": [], "all_units": ours,
            "elapsed": 40.0, "towers": [], "enemy_towers": [], "our_towers": [],
            "enemy_units": [], "new_enemy": None}


def _reset():
    engine._RECENT.clear()
    engine._MEMT["last"] = -1e9
    engine._LASTDEPLOY["name"], engine._LASTDEPLOY["t"] = None, -1e9
    engine._RATE["log"].clear()
    engine._HOLD["start"], engine._HOLD["last"] = None, 0.0
    engine._LANE["flip"] = 0


def support_target(lead_y):
    _reset()          # every call must look like a fresh match, or the previous deploy suppresses this one
    d = decide(make_state(lead_y), REGISTRY["9.10"])
    assert d is not None and d["reason"].startswith("SUPPORT"), d
    return d["target"][1], d["reason"]


def test_support_target_moves_with_the_lead_unit():
    """The whole point: two different leads must produce two different targets."""
    y_a, _ = support_target(580)   # lead has not crossed; support must not sit at a fixed spot
    y_b, _ = support_target(619)
    assert y_a != y_b, f"constant target again: {y_a} == {y_b}"


def test_support_lands_behind_the_lead_and_never_further_back_than_join_y():
    join_y = REGISTRY["9.10"].support_join_y
    for lead in (580, 590, 600, 619):
        y, _ = support_target(lead)
        assert y > lead, f"support placed in front of the lead: lead={lead} target={y}"
        assert y <= join_y, f"support placed further back than join_y={join_y}: {y}"


def test_support_that_would_land_on_top_of_the_lead_is_pushed_back():
    """pad is positive, but guard the case where a strategy sets pad<=0 - the card must stay behind."""
    s = REGISTRY["9.10"]
    old = s.support_gap
    s.support_gap = 0
    try:
        y, _ = support_target(590)
        assert y > 590, f"support landed on the lead at y={y}"
    finally:
        s.support_gap = old
