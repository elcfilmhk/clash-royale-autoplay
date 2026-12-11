"""The tower timeline is per-match state.

Block 58 (2026-12-11) logged tower events in ONE of 48 matches: `_tw` was created with
`getattr(self, "_tw", None)` and the Runner object lives for the whole block, so the first match's
final counts were carried into every later match. A timeline that starts at 0/0 can only ever
report "TOOK", and after the first match it reports nothing at all — which is why the review's
"median time to first tower lost" had two samples from 48 matches.
"""
from autoplay.tower_timeline import TowerTimeline
from autoplay.runner import Runner


def _feed(tl, counts, t0=0.0, step=1.0):
    """Feed (ours, theirs) reads one per step and collect the events they emit."""
    events = []
    for i, (ours, theirs) in enumerate(counts):
        events += tl.update(ours, theirs, t0 + i * step)
    return events


def test_a_drop_must_hold_for_the_debounce_before_it_counts():
    tl = TowerTimeline(2, 3)
    # four reads at 1 tower: not yet a transition
    assert _feed(tl, [(1, 3)] * 4) == []
    # the fifth read confirms it
    assert _feed(tl, [(1, 3)], t0=10.0) == [("LOST", 10.0)]
    assert tl.ours == 1


def test_a_flickering_bar_is_not_a_tower_loss():
    tl = TowerTimeline(2, 3)
    events = _feed(tl, [(1, 3), (1, 3), (1, 3), (2, 3), (1, 3), (1, 3), (1, 3)])
    assert events == []
    assert tl.ours == 2


def test_two_towers_lost_in_one_read_emit_two_events():
    tl = TowerTimeline(2, 3)
    events = _feed(tl, [(0, 3)] * 5)
    assert events == [("LOST", 4.0), ("LOST", 4.0)]


def test_took_and_lost_are_tracked_independently():
    tl = TowerTimeline(2, 3)
    ev = _feed(tl, [(2, 2)] * 5)      # our side unchanged, theirs drops
    assert ev == [("TOOK", 4.0)]
    ev = _feed(tl, [(1, 2)] * 5, t0=20.0)
    assert ev == [("LOST", 24.0)]


def test_a_new_match_gets_a_new_timeline_not_the_last_matchs_totals():
    # match 1 ends with zero of our towers standing
    first = TowerTimeline(2, 3)
    _feed(first, [(0, 3)] * 5)
    assert first.ours == 0 and first.lost_at == [4.0, 4.0]

    # match 2 starts 2 vs 3 from the screen, so nothing has been lost yet
    second = TowerTimeline(2, 3)
    assert second.ours == 2 and second.theirs == 3
    assert second.lost_at == [] and second.taken_at == []


def test_the_runner_clears_the_timeline_between_matches():
    r = Runner.__new__(Runner)
    r._tw = TowerTimeline(0, 0)          # left over from a finished match
    r._reset_tower_timeline()
    assert r._tw is None
