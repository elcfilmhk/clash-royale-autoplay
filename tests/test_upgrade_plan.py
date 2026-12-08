"""The upgrade planner must only nominate cards that can actually be upgraded.

Gold prices are deliberately NOT hardcoded: a table that is wrong by one row spends the wrong 4,000 gold, and
prices differ by rarity and change with updates. The planner ranks candidates; the actuator reads the real
price off the card panel and refuses anything above what it holds.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from tools.upgrade_plan import parse_copies, plan, render  # noqa: E402


def test_parse_copies_handles_the_real_format():
    assert parse_copies("114/100") == (114, 100)
    assert parse_copies("2/10") == (2, 10)
    assert parse_copies(None) == (0, 0)
    assert parse_copies("garbage") == (0, 0)


def _write(tmp_path, cards, gold=90000):
    p = tmp_path / "collection.json"
    p.write_text(json.dumps({"gold": gold, "cards": cards}), encoding="utf-8")
    return str(p)


def test_only_cards_with_enough_copies_are_candidates(tmp_path):
    p = _write(tmp_path, {
        "Cannon": {"level": 6, "copies": "114/100"},
        "Giant": {"level": 6, "copies": "1/20"},
    })
    out = plan(p)
    assert [c["name"] for c in out["candidates"]] == ["Cannon"]
    assert [c["name"] for c in out["blocked"]] == ["Giant"]


def test_reserve_is_subtracted_from_the_budget(tmp_path):
    p = _write(tmp_path, {"Cannon": {"level": 6, "copies": "114/100"}}, gold=25000)
    out = plan(p, reserve=20000)
    assert out["budget"] == 5000


def test_deck_cards_sort_first_even_when_further_behind(tmp_path):
    p = _write(tmp_path, {
        "Skeletons": {"level": 1, "copies": "900/2"},   # big gap, not in deck
        "Cannon": {"level": 6, "copies": "114/100"},    # in deck
    })
    out = plan(p)
    assert out["candidates"][0]["name"] == "Cannon"


def test_max_level_cards_are_never_nominated(tmp_path):
    p = _write(tmp_path, {"Cannon": {"level": 14, "copies": "9999/0"}})
    assert plan(p)["candidates"] == []


def test_render_says_so_when_nothing_is_upgradeable(tmp_path):
    p = _write(tmp_path, {"Giant": {"level": 6, "copies": "1/20"}})
    text = render(plan(p))
    assert "No card has enough copies" in text
