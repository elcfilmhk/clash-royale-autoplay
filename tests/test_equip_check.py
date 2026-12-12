"""Deck matching must be exact on the card SET, and must refuse to guess.

Why: nothing in the bot changes the in-game deck. data/decks.json only describes what the hand reader expects, so
the two drifted silently - on 2026-12-12 every "team B" run fed the reader Battle Ram/Valkyrie/Cannon/Arrows while
the tablet had the ladder deck equipped. All the low-confidence readings from those runs measured the mismatch, not
the decoder.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from tools.equip_check import match_deck  # noqa: E402

DECKS = {
    "decks": {
        "spear-giant": {"cards": ["Goblins", "Archers", "Minions", "Spear Goblins",
                                  "Fireball", "Giant", "Mini P.E.K.K.A", "Musketeer"]},
        "battle-ram-spawn": {"cards": ["Battle Ram", "Valkyrie", "Spear Goblins", "Cannon",
                                       "Goblin Hut", "Archers", "Minions", "Arrows"]},
    }
}

LADDER = ["Goblins", "Archers", "Minions", "Spear Goblins", "Fireball", "Giant", "Mini P.E.K.K.A", "Musketeer"]


def test_exact_set_matches_ignoring_order():
    shuffled = list(reversed(LADDER))
    name, missing, extra = match_deck(shuffled, DECKS)
    assert name == "spear-giant", (name, missing, extra)


def test_one_card_off_is_not_a_match():
    """7 of 8 must NOT silently pass - that is how a wrong deck gets played for two days."""
    names = LADDER[:-1] + ["Cannon"]
    name, missing, extra = match_deck(names, DECKS)
    assert name is None, f"matched {name} on a 7/8 deck"
    assert "Musketeer" in missing and "Cannon" in extra


def test_unknown_names_return_no_match():
    names = ["Nothing"] * 8
    name, missing, extra = match_deck(names, DECKS)
    assert name is None


def test_team_b_deck_is_recognised():
    names = ["Battle Ram", "Valkyrie", "Spear Goblins", "Cannon", "Goblin Hut", "Archers", "Minions", "Arrows"]
    name, _, _ = match_deck(names, DECKS)
    assert name == "battle-ram-spawn", name


def test_the_real_decks_file_still_matches_the_ladder_deck():
    """Guards the shipped data: the equipped ladder deck must exist verbatim in data/decks.json."""
    path = os.path.join(os.path.dirname(__file__), "..", "data", "decks.json")
    decks = json.load(open(path))
    name, missing, extra = match_deck(LADDER, decks)
    assert name is not None, f"ladder deck not present verbatim: missing={missing} extra={extra}"
