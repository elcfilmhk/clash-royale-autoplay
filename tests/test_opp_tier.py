"""Opponent strength must be readable from a frame, and never guessed from noise.

The dataset knew our trophy delta and nothing about the opponent, so "was that loss reasonable?" had no answer.
These fixtures are real OCR reads from the tablet HUD, including the ones that previously produced a WRONG
number: the result screen's "+30" and the crown counter "2" both sit in the same band as the cup count.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from autoplay.opp_tier import (  # noqa: E402
    gap_bucket, our_rating, our_trophies_from_lines, reading, trophies_from_lines,
)


def line(text, y, conf=0.9, x0=20, x1=200):
    return {"text": text, "conf": conf, "x0": x0, "y0": y, "x1": x1, "y1": y + 30}


# A real mid-match HUD read: opponent 2362 cups, timer and card names around it.
MID_MATCH = [
    line("2362", 24),
    line("剩餘時間：", 40),
    line("1:51", 40),
    line("無部落", 62),
    line("下一張：", 1220),
    line("1秒", 1220),
]


def test_reads_the_opponent_cups():
    assert trophies_from_lines(MID_MATCH) == 2362


def test_ignores_the_timer():
    """1:51 is not a full-digit string, but a bare '151' timer must not win either - it sits below the HUD."""
    assert trophies_from_lines([line("151", 900)]) is None


def test_ignores_crown_counters():
    """A single digit is a crown count or a card cost, never a rating."""
    assert trophies_from_lines([line("2", 20), line("3", 22)]) is None


def test_ignores_trophy_delta_on_the_result_screen():
    """'+30' and '-27' are deltas. Reading them as ratings was a real failure mode of the loose parser."""
    assert trophies_from_lines([line("+30", 20), line("-27", 60)]) is None


def test_ignores_low_confidence_noise():
    assert trophies_from_lines([line("2362", 24, conf=0.2)]) is None


def test_prefers_the_topmost_candidate():
    """Gold and card counts can appear in the band on some screens; the cups are highest."""
    lines = [line("1450", 30), line("6200", 120)]
    assert trophies_from_lines(lines) == 1450


def test_out_of_range_values_are_rejected():
    assert trophies_from_lines([line("12", 20)]) is None        # below any real match
    assert trophies_from_lines([line("10000", 20)]) is None     # longer than a ladder rating


def test_reads_our_lobby_cups_from_the_centre_band():
    lines = [
        line("89405+", 22, conf=0.3, x0=422, x1=572),
        line("123456", 269, conf=1.0, x0=44, x1=154),
        line("5/10", 264, conf=0.5, x0=568, x1=638),
        line("720", 280, conf=1.0, x0=356, x1=414),
        line("12", 748, conf=0.5, x0=58, x1=124),
    ]
    assert our_trophies_from_lines(lines) == 720


def test_ambiguous_lobby_cups_are_not_guessed():
    lines = [
        line("720", 280, conf=1.0, x0=356, x1=414),
        line("735", 280, conf=0.8, x0=420, x1=480),
    ]
    assert our_trophies_from_lines(lines) is None


def test_unreadable_returns_none_not_a_guess():
    assert trophies_from_lines([]) is None
    assert reading(None)["opp_trophies"] is None
    assert reading(2362) == {"opp_trophies": 2362, "opp_trophies_source": "hud"}


def test_our_rating_reconstructs_from_anchor_and_deltas():
    vals, broken = our_rating(600, ["+30", "-27", "+30"])
    assert vals == [630, 603, 633]
    assert broken is False


def test_a_missing_delta_breaks_the_chain_instead_of_drifting():
    """Silently carrying the old number forward would invent a rating that never existed."""
    vals, broken = our_rating(600, ["+30", None, "+30"])
    assert vals[0] == 630 and vals[1] is None and vals[2] is None
    assert broken is True


@pytest.mark.parametrize("delta,label", [
    (None, "unknown"), (-900, ">=500 below"), (-300, "150-500 below"),
    (0, "within 150"), (120, "within 150"), (300, "150-500 above"), (800, ">=500 above"),
])
def test_gap_buckets(delta, label):
    assert gap_bucket(delta) == label
