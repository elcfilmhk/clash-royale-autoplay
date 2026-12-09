"""When did a tower actually fall — measured per lane, not by counting bars.

v9.9 logged `len(our_towers)` per frame and printed LOST whenever the count dropped. That rule lies, because a
tower's HP bar reads zero whenever a troop stands on it. Replaying the 12 match segments in the 9 recorded
dumps (4 of the files contain a second match after the result screen): **28 dark runs shorter than 10 frames
against 15 that lasted 10 or more** — so a count-based log files roughly two false losses for every real one,
each dated to whatever moment a unit happened to be standing on the bar. The counter also was never reset
between matches, so a series carried one match's tower count into the next.

Three things make this honest:

1. **Lane identity, not a count.** Our princess towers sit at x=215 and x=610, theirs at the same x on the
   other row. Track each lane's bar width separately, so a fall is attributable to a lane instead of being
   inferred from a number that also moves when the detector blinks.
2. **Anchor check.** A tower bar is anchored at a fixed left edge (174 / 569) and shrinks toward it; a unit's
   HP bar in the same row is not anchored there. Bars whose left edge is far from the anchor are ignored, so
   a friendly troop cannot stand in for its own tower.
3. **Still dark on the final frame.** A lane is booked lost only if its bar is still dark at the end of the
   match AND has been dark for at least DEBOUNCE frames. A mid-match blink always recovers, so it cannot pass
   the first test, and clearing the booking on recovery stops its timestamp from sticking to a later real
   fall. A blink that happens to still be dark when the match ends is indistinguishable from a death and is
   booked as one — a limit of the observation, not something a rule can tighten.

The loss is dated to the FIRST dark frame, not to the frame the debounce expired: the debounce confirms, it
does not grant the tower three more frames of life.

It also records the width each lane ended on. "Lost at 12 s" and "ground down to 0 over two minutes" are
different failures and a count could not tell them apart.

No device needed: unit-testable with synthetic frame sequences.
"""

TOWER_DEAD_W = 10          # bar width at/below this: destroyed, or fully occluded
DEBOUNCE = 3               # consecutive dark frames before a lane can be booked as lost
LANE_X = (215, 610)        # our princess towers (engine.TOWER_X); the midline is 412
LANE_TOL = 70              # a bar centre further than this from a lane centre is not a lane tower. The bars
                           # span x 174-257 and 569-652 and a damaged bar shrinks toward its LEFT edge, so the
                           # useful centres are ~174-215 and ~569-610; 70 keeps both without reaching the midline.
LANE_LEFT = (174, 569)     # left edge each tower bar is anchored to, at every width
ANCHOR_TOL = 14            # ...and a bar's left edge must sit this close to its lane's anchor
FULL_W = 83                # OUR princess tower bar, undamaged. The enemy's reads wider (measured 85-98 in the
                           # recorded frames), so the sanity cap is separate and the anchor does the real work.
MAX_BAR_W = 105            # wider than any princess bar; a king tower bar is >=110 and is not a lane.


def lane_of(x):
    """'L' / 'R' for a bar centre near one of the princess towers, else None."""
    if x is None:
        return None
    best = min(range(len(LANE_X)), key=lambda i: abs(x - LANE_X[i]))
    if abs(x - LANE_X[best]) > LANE_TOL:
        return None
    return ("L", "R")[best]


class _Side:
    """One side's two lanes."""

    def __init__(self, debounce=DEBOUNCE, dead_w=TOWER_DEAD_W):
        self.debounce = debounce
        self.dead_w = dead_w
        self.seen = set()
        self.width = {}
        self.min_w = {}
        self._below = {}
        self._dark_since = {}
        self.at = {}

    def update(self, detected, elapsed):
        """detected: {lane: width} for lanes present in this frame."""
        for lane in self.seen:
            w = detected.get(lane, 0)      # seen before, absent now -> the bar is gone
            self._apply(lane, w, elapsed)
        for lane, w in detected.items():
            if lane not in self.seen:
                self.seen.add(lane)
                self._apply(lane, w, elapsed)

    def gap(self):
        """A frame we could not observe (elixir unreadable).

        The dark-run counter restarts because a run of dark frames we did not see is not a run we measured.
        A lane already booked keeps its booking: the bar has not been seen bright again, and only a bright
        sighting may cancel a fall.
        """
        self._below.clear()
        self._dark_since.clear()

    def lost(self):
        """Lanes that are gone, as {lane: first_dark_s}.

        A lane is booked when its bar has been dark for `debounce` consecutive OBSERVED frames, and is
        un-booked the moment the bar is seen bright again. So a blink cancels itself as soon as it recovers -
        which is also what stops its timestamp from sticking to a real fall ninety seconds later - while a
        tower that really fell is never seen bright again and keeps the time it went dark.
        """
        return dict(self.at)

    def _apply(self, lane, w, elapsed):
        w = int(w)
        self.width[lane] = w
        prev = self.min_w.get(lane)
        self.min_w[lane] = w if prev is None else min(prev, w)
        if w <= self.dead_w:
            if self._below.get(lane, 0) == 0:
                self._dark_since[lane] = round(float(elapsed or 0.0), 1)
            self._below[lane] = self._below.get(lane, 0) + 1
            if self._below[lane] >= self.debounce and lane not in self.at:
                self.at[lane] = self._dark_since.get(lane, round(float(elapsed or 0.0), 1))
        else:
            # Seen bright: not a loss, and any earlier booking is withdrawn. Clearing `at` is essential -
            # without it a blink at 5 s permanently dates a real fall at 48 s as 5 s.
            self._below[lane] = 0
            self._dark_since.pop(lane, None)
            self.at.pop(lane, None)


class TowerWatch:
    """Per-lane tower HP for one match.

    `observe(state, elapsed)` once per frame; `summary()` at the end feeds the results row.
    """

    def __init__(self, full=FULL_W, debounce=DEBOUNCE, dead_w=TOWER_DEAD_W):
        self.full = full
        self.ours = _Side(debounce, dead_w)
        self.theirs = _Side(debounce, dead_w)

    @staticmethod
    def _by_lane(bars):
        """{lane: width}, keeping only bars anchored where a tower bar is."""
        out = {}
        for b in bars or []:
            lane = lane_of(b.get("x"))
            w = b.get("w")
            if lane is None or w is None:
                continue
            w = int(w)
            if w > MAX_BAR_W:
                continue                                   # wider than any princess bar
            left = int(b.get("x")) - w // 2                 # bars shrink toward their left edge
            if abs(left - LANE_LEFT[("L", "R").index(lane)]) > ANCHOR_TOL:
                continue                                   # not anchored: a unit's bar, not the tower's
            out[lane] = max(out.get(lane, 0), w)
        return out

    def observe(self, state, elapsed):
        state = state or {}
        self.ours.update(self._by_lane(state.get("our_towers")), elapsed)
        self.theirs.update(self._by_lane(state.get("enemy_towers")), elapsed)

    def gap(self):
        """A live frame we could not read (elixir unreadable). Neither side is observed, and no dark run is
        carried across it - see `_Side.gap`."""
        self.ours.gap()
        self.theirs.gap()

    def summary(self):
        o, t = self.ours, self.theirs
        lost = o.lost()
        taken = t.lost()
        return {
            "tower_bar_w": {k: int(v) for k, v in o.width.items()},
            "tower_bar_w_frac": {k: round(v / float(self.full), 2) for k, v in o.width.items()},
            "tower_bar_w_min": {k: int(v) for k, v in o.min_w.items()},
            "first_our_tower_lost_s": min(lost.values()) if lost else None,
            "our_towers_lost": len(lost),
            "towers_lost_at": dict(lost),
            "first_enemy_tower_taken_s": min(taken.values()) if taken else None,
            "enemy_towers_taken": len(taken),
        }
