"""Bar classification after the 2026-12-24 sensing fix.

Three measured defects (loss-forensics-v727.md): a real troop bar at range is 18-32 px wide and can be
3 px tall (clip 064853 t=6: 175,732,w=18,h=3) and the old `h <= 3 -> tower` rule deleted it; a troop
attacking a tower is stationary by design so `still_there` must not turn it into a tower; static narrow
phantom bars (x=677 w=18) must not become threats.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from autoplay.senses import classify_bars  # noqa: E402


def bar(side="enemy", x=300, y=800, w=20, h=6):
    return {"side": side, "x": x, "y": y, "w": w, "h": h}


def test_narrow_sliver_is_a_unit_not_a_tower():
    b = bar(x=175, y=732, w=18, h=3)
    units, towers = classify_bars([b], prev=[])
    assert units == [b] and towers == []


def test_wide_sliver_is_trim():
    b = bar(w=60, h=3)
    units, towers = classify_bars([b], prev=[])
    assert towers == [b] and units == []


def test_king_bar_is_a_tower():
    b = bar(x=400, y=180, w=120, h=12)
    units, towers = classify_bars([b], prev=[])
    assert towers == [b] and units == []


def test_stationary_attacker_below_river_stays_a_unit():
    b = bar(x=525, y=820, w=24, h=8)
    units, towers = classify_bars([b], prev=[dict(b)])
    assert units == [b] and towers == []


def test_static_narrow_bar_above_river_is_scenery():
    b = bar(x=300, y=600, w=24, h=8)
    units, towers = classify_bars([b], prev=[dict(b)])
    assert towers == [b] and units == []


def test_moving_bar_is_a_unit():
    b = bar(x=300, y=600)
    units, towers = classify_bars([b], prev=[bar(x=330, y=600)])
    assert units == [b] and towers == []
