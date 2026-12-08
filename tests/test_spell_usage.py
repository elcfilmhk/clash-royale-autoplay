"""Spells are never cycle cards.

Measured defect: across recent ladder runs, Fireball was deployed 70+ times and **every single one** was a CYCLE
call - `CYCLE at 5.23 elixir -> Fireball (4)` - thrown at the enemy side with no target. It never once fired on the
cluster or tower-finish rules where a spell is worth its elixir.

Cause: the no-repeat guard added in v7.24 selected its replacement card from `hand` (which contains spells) instead
of `troops`. This test pins the behaviour so it cannot come back.

Run: pytest tests/test_spell_usage.py -q
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import autoplay.engine as engine  # noqa: E402
from autoplay.strategy import REGISTRY  # noqa: E402

SPELLS = {"Fireball", "Arrows"}


def _reset():
    engine._RECENT.clear()
    engine._MEMT["last"] = -1e9
    engine._LASTDEPLOY["name"], engine._LASTDEPLOY["t"] = None, -1e9
    engine._LAST["name"], engine._LAST["t"] = None, -1e9
    engine._RATE["log"].clear()
    engine._HOLD["start"], engine._HOLD["last"] = None, 0.0
    engine._LANE["flip"] = 0


@pytest.fixture(autouse=True)
def clean():
    _reset()
    yield
    _reset()


def state(elixir, hand, elapsed=40.0, enemy_units=()):
    return {
        "elixir": elixir,
        "hand": hand,
        "elapsed": elapsed,
        "threats": [],
        "all_units": list(enemy_units),
        "enemy_towers": [{"x": 200, "w": 1400}, {"x": 600, "w": 1400}],
        "our_units": [], "enemy_units": list(enemy_units), "units": [],
        "our_towers": [{"x": 200, "w": 83}, {"x": 600, "w": 83}],
    }


CYCLE_HAND = [{"name": "Fireball", "cost": 4}, {"name": "Giant", "cost": 5},
              {"name": "Musketeer", "cost": 4}, {"name": "Mini P.E.K.K.A", "cost": 4}]
SPELLS_ONLY = [{"name": "Fireball", "cost": 4}, {"name": "Arrows", "cost": 3},
               {"name": "Fireball", "cost": 4}, {"name": "Arrows", "cost": 3}]


def test_shipped_build_has_spells_on():
    """The whole point: a deck with a spell must be able to use it."""
    assert REGISTRY["9.3"].spells_enabled is True
    assert REGISTRY["9.1"].spells_enabled is False      # the build that could only cycle it


@pytest.mark.parametrize("version", ["9.3", "9.1", "9.0"])
def test_cycle_never_picks_a_spell(version):
    """Several affordable troops in hand - the cycle card must be one of them, never the Fireball."""
    s = REGISTRY[version]
    st = state(6.0, CYCLE_HAND)
    for step in range(5):
        st["elapsed"] = 40.0 + step * 4
        d = engine.decide(st, s)
        if d:
            assert d["card"]["name"] not in SPELLS, (
                f"v{version} cycled a spell: {d['card']['name']} via {d['reason']}")


def test_spell_only_hand_holds_instead_of_wasting_the_spell():
    """If nothing but spells is playable, the right move is to bank - not to throw a 4-elixir Fireball away."""
    s = REGISTRY["9.3"]
    d = engine.decide(state(6.0, SPELLS_ONLY), s)
    assert d is None, f"a spell was spent with no target: {d['card']['name']} ({d['reason']})"


def test_spell_still_fires_on_a_measured_cluster():
    """The fix must not disable spells entirely: a dense cluster is exactly what a spell is for.

    `fireball_min_elixir` is 8.0 - the strategy deliberately refuses to spell below that bar, so the reserve can be
    refilled for the defence that follows. The fixture has to respect it or it tests the wrong thing.
    """
    s = REGISTRY["9.3"]          # the build that actually enables the spell rules
    assert s.spells_enabled, "v9.3 is supposed to ship with spells on"
    cluster = [{"side": "theirs", "x": 540 + i * 8, "y": 520 + i * 4, "w": 30, "kind": "unit"} for i in range(8)]
    # No Giant in hand: with the win condition available the bot rightly pushes instead, so leaving it out isolates
    # the spell rule from the push rule.
    no_wincon = [h for h in CYCLE_HAND if h["name"] != "Giant"] + [{"name": "Knight", "cost": 3}]
    d = engine.decide(state(9.0, no_wincon, enemy_units=cluster), s)
    assert d is not None, "no decision against a six-unit cluster"
    assert d["card"]["name"] in SPELLS, f"expected a spell on the cluster, got {d['card']['name']}: {d['reason']}"



def test_low_confidence_cycle_never_picks_a_spell():
    """The v9.4 low-confidence path picks by cost and slot, and a misassigned slot carries a wrong cost.

    Measured on the 30-match block: 49 Fireball deploys, 40 of them "LOW-CONF CYCLE". The confident CYCLE guard
    did not cover this path.
    """
    s = REGISTRY["9.3"]
    engine._LOWCONF["slot"], engine._LOWCONF["t"] = None, -1e9     # the gap gate is module state; isolate it
    hand = [{"name": "Fireball", "cost": 4, "slot": 0}, {"name": "Arrows", "cost": 3, "slot": 1}]
    st = state(6.0, hand)
    d = engine._low_confidence_cycle(st, s, hand)
    assert d is None, f"low-confidence cycle spent a spell: {d['card']['name']} ({d['reason']})"


def test_low_confidence_cycle_still_plays_troops():
    """The fix must not disable the path entirely - it exists because the hand cannot be read confidently."""
    s = REGISTRY["9.3"]
    engine._LOWCONF["slot"], engine._LOWCONF["t"] = None, -1e9
    hand = [{"name": "Fireball", "cost": 4, "slot": 0}, {"name": "Knight", "cost": 3, "slot": 2}]
    st = state(6.0, hand)
    d = engine._low_confidence_cycle(st, s, hand)
    assert d is not None and d["card"]["name"] == "Knight", d
