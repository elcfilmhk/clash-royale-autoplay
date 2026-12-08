"""The recorded low-confidence percentage must use the same formula as the gate.

The verification pass on PR #12 found the fix stopped at the gate: `runner.py` still summed four margins against
0.15, so on one real frame the meter read 0.434 while the gate read 0.108 - the same frame, 4x apart. The number
in results.jsonl therefore still carried the affordability confound the whole PR was about.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest  # noqa: E402

from autoplay.runner import _is_low_conf, _pick_trophy_delta  # noqa: E402
from autoplay.strategy import REGISTRY  # noqa: E402


def hand(*margins, cost=3, ready=True):
    return [{"name": f"c{i}", "cost": cost, "margin": m, "amb": m < 0.12, "ready": ready}
            for i, m in enumerate(margins)]


def test_four_weak_slots_are_low_confidence():
    """Four 0.05 margins sum to 0.20, which the old meter called CONFIDENT while every slot was ambiguous."""
    assert _is_low_conf(hand(0.05, 0.05, 0.05, 0.05), 10, REGISTRY["9.4"]) is True


def test_one_weak_slot_and_four_weak_slots_agree():
    """Scale invariance: the same per-slot margins must give the same answer regardless of elixir."""
    one = _is_low_conf(hand(0.05), 10, REGISTRY["9.4"])
    four = _is_low_conf(hand(0.05, 0.05, 0.05, 0.05), 10, REGISTRY["9.4"])
    assert one == four == True  # noqa: E712


def test_a_clear_hand_is_not_low_confidence():
    assert _is_low_conf(hand(0.30, 0.25, 0.28, 0.22), 10, REGISTRY["9.4"]) is False


def test_unaffordable_cards_are_not_counted_against_the_frame():
    """Only playable slots count, matching the gate: a greyed-out hand is not 'unreadable', it is unaffordable."""
    assert _is_low_conf(hand(0.05, 0.05, cost=9), 3, REGISTRY["9.4"]) is False


def test_trophy_delta_skips_cup_counts_instead_of_dropping_the_field():
    """['+7481', '-29'] carries a real -29; the old take-first-then-null version stored None."""
    rows = [{"text": "+7481"}, {"text": "-29"}]
    assert _pick_trophy_delta(rows) == "-29"


def test_trophy_delta_is_none_when_every_candidate_is_implausible():
    assert _pick_trophy_delta([{"text": "+9999"}, {"text": "-2895"}]) is None


def test_trophy_delta_accepts_a_normal_change():
    assert _pick_trophy_delta([{"text": "+30"}]) == "+30"
    assert _pick_trophy_delta([]) is None


def test_floor_above_the_mean_cap_warns_instead_of_silently_capping():
    """`min(floor, 0.12)` silently ignored anyone tightening the gate. It must say so."""
    from autoplay.engine import MEAN_FLOOR_CAP, _hand_gap_floor

    class Tight:
        hand_gap_mode = "mean"
        hand_gap_floor = 0.30

    with pytest.warns(RuntimeWarning):
        assert _hand_gap_floor(Tight()) == MEAN_FLOOR_CAP
