"""v10.0 makes the PUSH card configurable so a deck without a Giant can attack.

The rule read `_pick(hand, "Giant", e)`. battle-ram-bridge has no Giant, so PUSH could never fire: the bot would
only cycle and defend, which is not a test of that deck at all. The card is now the strategy's `wincon_card`.

Mutation check: putting "Giant" back into engine.py makes the Battle Ram test fail.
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


def state_with(cards, elixir=9.5):
    hand = [{"name": n, "cost": c, "slot": i + 1, "ready": True, "conf": 0.7, "margin": 0.5, "amb": False}
            for i, (n, c) in enumerate(cards)]
    return {"elixir": elixir, "hand": hand, "threats": [], "all_units": [], "elapsed": 90.0, "towers": [],
            "enemy_towers": [{"x": 200, "w": 83}, {"x": 600, "w": 83}], "our_towers": [],
            "enemy_units": [], "new_enemy": None}


BRIDGE_DECK = [("Battle Ram", 4), ("Valkyrie", 4), ("Goblins", 2), ("Cannon", 3),
               ("Musketeer", 4), ("Archers", 3), ("Minions", 3), ("Spear Goblins", 2)]
SPEAR_GIANT = [("Knight", 3), ("Archers", 3), ("Minions", 3), ("Spear Goblins", 2),
               ("Fireball", 4), ("Giant", 5), ("Mini P.E.K.K.A", 4), ("Musketeer", 4)]


def test_battle_ram_deck_pushes_with_the_ram():
    _reset()
    # engine reads four slots at a time; give it the ram plus a support card
    d = decide(state_with([("Battle Ram", 4), ("Musketeer", 4), ("Archers", 3), ("Cannon", 3)], elixir=8.0), REGISTRY["10.0"])
    assert d is not None, "no decision at 9.5 elixir"
    assert d["card"]["name"] == "Battle Ram", d["card"]["name"]
    assert d["reason"].startswith("PUSH Battle Ram"), d["reason"]
    assert d["target"][1] == REGISTRY["10.0"].giant_target_y, d["target"]


def test_spear_giant_deck_still_pushes_with_the_giant():
    _reset()
    d = decide(state_with([("Giant", 5), ("Musketeer", 4), ("Archers", 3), ("Knight", 3)], elixir=9.5), REGISTRY["9.12"])
    assert d is not None and d["card"]["name"] == "Giant", d and d["card"]["name"]


def test_a_deck_with_neither_card_cannot_push():
    """Guards the old silent failure: no win-condition card in hand must not invent one."""
    _reset()
    d = decide(state_with([("Valkyrie", 4), ("Goblins", 2), ("Cannon", 3), ("Archers", 3)]), REGISTRY["10.0"])
    assert d is None or not d["reason"].startswith("PUSH"), d and d["reason"]
