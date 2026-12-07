"""Placement geometry: the corpus fit must land cards where the bot intends.

The corpus stores positions as arena tiles (18 x 32). Converting them to the 800x1340 screen is exactly the kind of
step that has bitten this project before - v6.8 clamped every deploy into one corner - and a silent axis flip is
invisible in the run log until the bot loses ten games.

Measured orientation (155,706 IL battles): the TEAM side is the TOP half of the replay grid - 86.3% of team plays
land at y<16, opponent 13.3%. So tile y=0 is OUR back wall and maps to the bottom of the screen (py ~1166), while
y=32 is the enemy back wall (py ~300). Getting this backwards puts every "fitted" placement in the opponent's half.

Run: pytest tests/test_placement_orientation.py -q
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from autoplay.engine import TOWER_X, clear_of_towers, corpus_placement  # noqa: E402

OUR_DECK = ("Giant", "Knight", "Musketeer", "Mini P.E.K.K.A",
            "Archers", "Minions", "Spear Goblins", "Fireball")

# screen bounds the bot taps inside (800x1340 screen)
X_MIN, X_MAX = 60, 740
Y_MIN, Y_MAX = 300, 1180
RIVER_Y = 620          # our half is y > RIVER_Y; the enemy half is above it


def fitted():
    out = {}
    for name in OUR_DECK:
        px = corpus_placement(name)
        if px:
            out[name] = px
    if not out:
        pytest.skip("data/policy_il.json not available")
    return out


def test_orientation_our_back_is_the_bottom_of_the_screen():
    """y=0 is our back wall -> the largest py. y=32 is the enemy back wall -> the smallest py."""
    from analysis.fit_policy import tile_px
    back_y = tile_px(9, 0)[1]        # our back wall, centre lane
    river_y = tile_px(9, 16)[1]      # the river
    enemy_y = tile_px(9, 31)[1]      # their back wall

    assert back_y > river_y > enemy_y, (
        f"tile y axis is inverted or mis-scaled: our back {back_y}, river {river_y}, enemy back {enemy_y}")
    assert back_y > 1000, f"our back wall should be near the bottom of the screen, got py={back_y}"
    assert enemy_y < 700, f"their back wall should be up the screen, got py={enemy_y}"


def test_tile_px_is_monotonic_and_inside_the_arena():
    from analysis.fit_policy import tile_px
    ys = [tile_px(9, t)[1] for t in range(0, 32, 4)]
    assert ys == sorted(ys, reverse=True), f"py must decrease as tile y grows, got {ys}"
    for tx in (0, 17):
        for ty in (0, 31):
            x, y = tile_px(tx, ty)
            assert X_MIN <= x <= X_MAX, f"x={x} outside the tap area for tile ({tx},{ty})"
            assert Y_MIN <= y <= Y_MAX, f"y={y} outside the tap area for tile ({tx},{ty})"


def test_every_fitted_placement_lands_inside_our_half():
    """A deck card dropped in the enemy half is only legal as a spell; troops must start on our side."""
    placements = fitted()
    spells = {"Fireball"}
    for name, (x, y) in placements.items():
        assert X_MIN <= x <= X_MAX, f"{name}: x={x} outside the tap area"
        assert Y_MIN <= y <= Y_MAX, f"{name}: y={y} outside the tap area"
        if name not in spells:
            assert y > RIVER_Y, f"{name} fitted at y={y}, which is the enemy half from our side"


def test_defensive_cards_sit_behind_the_tank():
    """Musketeer/Archers are the back-line units; the Giant starts nearer the river."""
    placements = fitted()
    if "Giant" not in placements:
        pytest.skip("no Giant placement fitted")
    tank_y = placements["Giant"][1]
    for name in ("Musketeer", "Archers"):
        if name in placements:
            assert placements[name][1] > tank_y, (
                f"{name} fitted at y={placements[name][1]} is not behind the Giant at y={tank_y}")


def test_clear_of_towers_never_pushes_into_the_corner():
    """Regression for the v6.8 corner clamp: shifting off a tower must move toward the lane centre."""
    for x in range(X_MIN, X_MAX + 1, 5):
        moved = clear_of_towers(x)
        assert X_MIN <= moved <= X_MAX, f"clear_of_towers({x}) -> {moved} left the playable area"
        # never further from the centre than the input by more than one tower radius, and never in the corner
        assert abs(moved - 400) <= max(abs(x - 400), 85) + 1, (
            f"clear_of_towers({x}) -> {moved} moved away from the lane centre")
    for tx in TOWER_X:
        out = clear_of_towers(tx)
        assert out not in (X_MIN, X_MAX), f"clear_of_towers({tx}) clamped to the edge: {out}"
        assert abs(out - tx) >= 80, "a card must not be dropped on a tower footprint"
