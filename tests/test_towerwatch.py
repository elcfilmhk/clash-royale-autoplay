"""TowerWatch must report a tower loss once, at the right second, and not on every occlusion blink.

The v9.9 logger counted `len(our_towers)`, so it booked a loss whenever a troop stood on the HP bar. Replaying
the 12 match segments in the 9 recorded dumps through that rule gives 28 short blinks against 15 sustained
deaths - about two false losses per real one, each printed at a different moment.

These tests pin the replaced rule, including the two failure modes a first draft shipped with: a blink's
timestamp sticking to a later real fall, and a dark run counted across frames the bot could not see.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from autoplay.towerwatch import DEBOUNCE, TowerWatch, lane_of  # noqa: E402


def bar(lane, w, y=838):
    """A bar as senses reports it: x is the CENTRE, and a damaged bar keeps its left edge (174 / 569)."""
    left = 174 if lane == "L" else 569
    return {"x": int(left + w / 2), "y": y, "w": w}


def frame(l_left=83, l_right=83, e_left=83, e_right=83):
    """A battle state with our two lanes and the enemy's two lanes."""
    return {"our_towers": [bar("L", l_left), bar("R", l_right)],
            "enemy_towers": [bar("L", e_left, y=200), bar("R", e_right, y=200)]}


def run(watch, states, dt=1.0):
    t = 0.0
    for st in states:
        watch.observe(st, t)
        t += dt
    return watch


def test_lane_identity():
    assert lane_of(215) == "L"
    assert lane_of(610) == "R"
    assert lane_of(190) == "L"             # a nearly-dead bar's centre sits near the left edge
    assert lane_of(412) is None            # dead centre belongs to neither lane
    assert lane_of(700) is None            # way off both lanes


def test_lane_attribution_holds_at_every_width():
    """The centre of a damaged bar moves as it shrinks. Every width must still land on its own lane."""
    for w in range(1, 84):
        for lane in ("L", "R"):
            b = bar(lane, w)
            assert lane_of(b["x"]) == lane, (lane, w, b["x"])


def test_a_friendly_unit_bar_does_not_stand_in_for_a_dead_tower():
    """our_towers is every blue bar in that row, including a troop's.

    The troop's bar here sits INSIDE the left lane's 70px centre window (so lane_of says 'L') but is not
    anchored at x=174 — which is the only thing that distinguishes it from the tower's own bar. Without the
    anchor check the max-per-lane rule adopts it and reports the dead lane as healthy.
    """
    w = TowerWatch()
    unit = {"x": 260, "y": 838, "w": 20}          # centre 260 -> 'L' window; left edge 250, 76px off anchor
    states = [frame()] + [{"our_towers": [unit, bar("R", 83)], "enemy_towers": frame()["enemy_towers"]}] * 4
    run(w, states)
    s = w.summary()
    assert lane_of(unit["x"]) == "L", "test premise: the troop's bar is inside the lane window"
    assert s["our_towers_lost"] == 1, s
    assert s["towers_lost_at"]["L"] == 1.0, s
    assert s["tower_bar_w"]["R"] == 83, s          # the untouched lane is still read normally
    assert s["tower_bar_w"]["L"] == 0, s           # L is gone, not "20 px left" from the troop's bar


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


def test_a_blink_does_not_date_a_later_death():
    """Regression: a 3-frame blink used to latch its timestamp, so a real fall at 48 s was reported at 5 s."""
    w = TowerWatch()
    states = [frame(), frame()] + [frame(l_left=0)] * 3 + [frame()] * 38 + [frame(l_left=0)] * 5
    run(w, states)
    s = w.summary()
    assert s["our_towers_lost"] == 1, s
    assert s["towers_lost_at"]["L"] == 43.0, s      # first dark frame of the second run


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
    assert s["tower_bar_w_min"]["L"] == 63
    assert s["tower_bar_w"]["L"] == 63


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


def test_a_gap_does_not_bridge_a_dark_run():
    """Frames the bot could not read must not count toward the debounce: 2 dark, a gap, 1 dark is not a death."""
    w = TowerWatch()
    states = [frame(), frame()]
    run(w, states)
    t = 2.0
    for w_dark in (0, 0):
        w.observe(frame(l_left=w_dark), t)
        t += 1
    for _ in range(10):                   # ten unreadable frames
        w.gap()
        t += 1
    w.observe(frame(l_left=0), t)         # one more dark frame, then the match ends
    assert w.summary()["our_towers_lost"] == 0, w.summary()


def test_a_blink_that_ends_the_match_is_booked_and_that_is_stated():
    """A dark run still open at the final frame is indistinguishable from a death, so it is booked.

    This is the documented limit of the observation, not a bug: nothing in the pixels can tell the two apart.
    """
    w = TowerWatch()
    states = [frame()] * 10 + [frame(l_left=0)] * (DEBOUNCE + 1)
    run(w, states)
    s = w.summary()
    assert s["our_towers_lost"] == 1, s
    assert s["towers_lost_at"]["L"] == 10.0
