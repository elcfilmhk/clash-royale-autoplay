"""Strength buckets must prefer recorded lobby ratings and never fabricate missing ones."""

from tools.strength_report import resolve_our_ratings


def test_stored_lobby_rating_is_used_without_an_anchor():
    ratings, sources = resolve_our_ratings([
        {"our_trophies": 720},
        {"our_trophies": 735},
    ])
    assert ratings == [720, 735]
    assert sources["stored"] == 2 and sources["unknown"] == 0


def test_a_stored_anchor_carries_forward_and_the_fallback_only_seeds_an_empty_series():
    """A stored lobby reading is the series anchor, so later rows inherit it instead of needing --anchor."""
    ratings, sources = resolve_our_ratings([
        {"our_trophies": 720},
        {"our_trophies": None},
        {},
    ], anchor=700)
    assert ratings == [720, 720, 720]
    assert sources["stored"] == 1 and sources["fallback"] == 0 and sources["carried"] == 2


def test_the_fallback_anchor_seeds_rows_when_nothing_is_stored():
    ratings, sources = resolve_our_ratings([{"our_trophies": None}, {}], anchor=700)
    assert ratings == [700, 700]
    assert sources["fallback"] == 1 and sources["carried"] == 1    # seeded once, then carried


def test_missing_rating_stays_unknown_without_an_anchor():
    ratings, sources = resolve_our_ratings([{}])
    assert ratings == [None]
    assert sources["stored"] == 0 and sources["fallback"] == 0 and sources["unknown"] == 1


def test_a_series_anchor_carries_the_recorded_deltas():
    """720 is the lobby reading at series start, not our rating for all eleven matches.

    Trusting it per row froze our rating at 720 while it actually fell toward 620, which flatters every opponent
    gap in the report.
    """
    rows = [{"our_trophies": 720, "trophy_delta": "-26"},
            {"trophy_delta": "-27"},
            {"trophy_delta": "+30"}]
    ratings, _ = resolve_our_ratings(rows)
    assert ratings == [720, 694, 667]


def test_a_missing_delta_carries_the_rating_but_a_contradictory_one_breaks_it():
    """No delta means no movement we can name. A -3096 delta is an OCR error and must not be trusted."""
    rows = [{"our_trophies": 720},
            {"trophy_delta": None},
            {"trophy_delta": "-3096"},
            {"trophy_delta": "+30"}]
    ratings, _ = resolve_our_ratings(rows)
    assert ratings == [720, 720, 720, None]
