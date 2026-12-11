"""Towers are not bars.

The live block logged `[towers] start ours=2 theirs=6` - six enemy towers on a board that has three. The bar
detector returns an HP bar for every troop, and the old filter accepted any enemy bar wider than 6 px anywhere
below y=300, so enemy units standing in their half were counted as towers. Our side had no width filter at all:
any friendly unit at y 780-900 counted (unit bars measure 19-20 px; a real tower bar is 83 px).

These tests are behavioural: they assert counts and widths, so zeroing the width floor or widening the y band
makes them fail. The earlier version of this area was only exercised on live frames, which is how an impossible
count survived in a log for hours.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from autoplay.senses import classify_towers  # noqa: E402


def bar(side, x, y, w):
    return {"side": side, "x": x, "y": y, "w": w, "h": 8}


def test_unit_bars_are_not_towers():
    raw = [
        # three real enemy towers
        bar("enemy", 200, 180, 83), bar("enemy", 400, 180, 83), bar("enemy", 600, 180, 83),
        # three enemy troops standing in their own half - 19-20 px bars, exactly what produced "theirs=6"
        bar("enemy", 240, 205, 19), bar("enemy", 330, 200, 20), bar("enemy", 520, 210, 19),
        # our two towers and one friendly troop in our half
        bar("ours", 220, 840, 83), bar("ours", 580, 840, 83), bar("ours", 370, 845, 19),
    ]
    enemy, ours = classify_towers(raw)
    assert len(enemy) == 3, [(b["x"], b["w"]) for b in enemy]
    assert len(ours) == 2, [(b["x"], b["w"]) for b in ours]
    assert all(b["w"] >= 25 for b in enemy + ours)


def test_a_damaged_tower_bar_still_counts():
    """A tower at 30% health is a ~25 px bar - it must not be filtered out with the units."""
    raw = [bar("enemy", 200, 180, 25), bar("enemy", 400, 180, 83)]
    enemy, _ = classify_towers(raw)
    assert len(enemy) == 2, [(b["x"], b["w"]) for b in enemy]


def test_bars_outside_the_tower_rows_are_ignored():
    raw = [
        bar("enemy", 200, 180, 83),      # a tower
        bar("enemy", 400, 320, 83),      # a wide bar, but not on the tower row
        bar("ours", 220, 840, 83),       # our tower
        bar("ours", 370, 700, 83),       # wide, but not on our tower row
    ]
    enemy, ours = classify_towers(raw)
    assert len(enemy) == 1, enemy
    assert len(ours) == 1, ours


def test_duplicate_detections_of_one_tower_merge():
    raw = [bar("enemy", 200, 180, 83), bar("enemy", 215, 184, 33), bar("enemy", 600, 180, 83)]
    enemy, _ = classify_towers(raw)
    assert len(enemy) == 2, enemy
    assert max(b["w"] for b in enemy) == 83
