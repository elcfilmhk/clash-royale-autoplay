"""TowerWatch must report a tower loss once, at the right second, and not on every occlusion blink.

The v9.9 logger counted `len(our_towers)`, so it booked a loss whenever a troop stood on the HP bar. Replaying
the 9 recorded matches through that rule gives 31 short blinks against 8 sustained deaths - four false losses
per real one, each printed at a different moment.

These tests pin the replaced rule: per-lane widths, debounced, absence counts only after the lane has been seen.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from autoplay.towerwatch import DEBOUNCE, TowerWatch, lane_of  # noqa: E402


def frame(l_left=83, l_right=83, e_left=83, e_right=83):
    """A battle state with our two lanes and the enemy's two lanes."""
    return {"our_towers": [{"x": 215, "y": 838, "w": l_left}, {"x": 610, "y": 838, "w": l_right}],
            "enemy_towers": [{"x": 215, "y": 200, "w": e_left}, {"x": 610, "y": 200, "w": e_right}]}


def run(watch, states, dt=1.0):
    t = 0.0
    for st in states:
        watch.observe(st, t)
        t += dt
    return watch


def test_lane_identity():
    assert lane_of(215) == "L"
    assert lane_of(610) == "R"
    assert lane_of(260) == "L"             # a damaged bar's centre drifts left as it shrinks; still the L lane
    assert lane_of(412) is None            # dead centre belongs to neither lane
    assert lane_of(700) is None            # way off both lanes


def test_one_frame_blink_is_not_a_loss():
    """A troop standing on the bar erases it for a frame. That must never be booked as a lost tower."""
    w = TowerWatch()
    states = [frame(), frame(), frame(l_left=0), frame(), frame()]
    run(w, states)
    s = w.summary()
    assert s["our_towers_lost"] == 0, s
    assert s["first_our_tower_lost_s"] is None


def test_sustained_death_is_booked_at_the_first_dark_frame():
    w = TowerWatch()
    states = [frame()] * 3 + [frame(l_right=0)] * (DEBOUNCE + 2)
    run(w, states)
    s = w.summary()
    assert s["our_towers_lost"] == 1, s
    # left lane alive, right lane gone; the death is dated when the bar first went dark (frame 3 -> t=3)
    assert set(s["towers_lost_at"]) == {"R"}, s
    assert s["towers_lost_at"]["R"] == 3.0, s


def test_a_lane_that_is_absent_counts_as_dead_only_after_being_seen():
    """Opening frames may not detect the bar at all. That is not a lost tower."""
    w = TowerWatch()
    run(w, [{"our_towers": [], "enemy_towers": []}] * 5)
    assert w.summary()["our_towers_lost"] == 0

    w2 = TowerWatch()
    states = [frame()] + [{"our_towers": [], "enemy_towers": []}] * (DEBOUNCE + 2)
    run(w2, states)
    s = w2.summary()
    assert s["our_towers_lost"] == 2, s           # both lanes were seen, then both vanished
    assert s["first_our_tower_lost_s"] == 1.0     # dated at the first frame after last sighting


def test_min_width_keeps_a_tower_that_was_only_damaged():
    """76% of the HP bar is not a loss - and the record should show it got that low."""
    w = TowerWatch()
    run(w, [frame()] * 2 + [frame(l_left=63)] * 4)
    s = w.summary()
    assert s["our_towers_lost"] == 0
    assert s["tower_hp_min"]["L"] == 63
    assert s["tower_hp"]["L"] == 63


def test_enemy_lanes_are_tracked_separately():
    w = TowerWatch()
    states = [frame()] * 2 + [frame(e_left=0)] * (DEBOUNCE + 1)
    run(w, states)
    s = w.summary()
    assert s["our_towers_lost"] == 0, s
    assert s["enemy_towers_taken"] == 1, s
    assert s["first_enemy_tower_taken_s"] == 2.0


def test_reset_between_matches():
    """A second match must start clean: the old counter leaked one match's state into the next."""
    w = TowerWatch()
    run(w, [frame()] + [frame(l_left=0)] * (DEBOUNCE + 1))
    assert w.summary()["our_towers_lost"] == 1
    w2 = TowerWatch()                     # a fresh watch per match, as play_match now does
    run(w2, [frame(), frame()])
    assert w2.summary()["our_towers_lost"] == 0


def test_a_long_blink_is_still_not_a_loss():
    """The dumps contain occlusion blinks up to 9 frames long. Even the longest must not book a loss."""
    w = TowerWatch()
    states = [frame(), frame()] + [frame(l_left=0)] * 9 + [frame()] * 4
    run(w, states)
    assert w.summary()["our_towers_lost"] == 0, w.summary()


def test_a_tower_dark_at_the_final_frame_is_booked():
    """The rule is 'still dark when the match ends', so this must count even if the run is short."""
    w = TowerWatch()
    states = [frame()] * 10 + [frame(l_left=0)] * 3
    run(w, states)
    s = w.summary()
    assert s["our_towers_lost"] == 1, s
    assert s["towers_lost_at"]["L"] == 10.0


def test_a_blink_does_not_inflate_the_count():
    """Three blinks in a row must still be zero losses - this is the v9.9 failure, replayed."""
    w = TowerWatch()
    states = []
    for _ in range(3):
        states += [frame(), frame(l_left=0), frame()]
    run(w, states)
    assert w.summary()["our_towers_lost"] == 0, w.summary()
