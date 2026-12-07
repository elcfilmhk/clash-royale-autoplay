"""Strength buckets must prefer recorded lobby ratings and never fabricate missing ones."""

from tools.strength_report import resolve_our_ratings


def test_stored_lobby_rating_is_used_without_an_anchor():
    ratings, sources = resolve_our_ratings([
        {"our_trophies": 720},
        {"our_trophies": 735},
    ])
    assert ratings == [720, 735]
    assert sources == {"stored": 2, "fallback": 0, "unknown": 0}


def test_anchor_only_fills_rows_with_no_stored_lobby_rating():
    ratings, sources = resolve_our_ratings([
        {"our_trophies": 720},
        {"our_trophies": None},
        {},
    ], anchor=700)
    assert ratings == [720, 700, 700]
    assert sources == {"stored": 1, "fallback": 2, "unknown": 0}


def test_missing_rating_stays_unknown_without_an_anchor():
    ratings, sources = resolve_our_ratings([{}])
    assert ratings == [None]
    assert sources == {"stored": 0, "fallback": 0, "unknown": 1}
