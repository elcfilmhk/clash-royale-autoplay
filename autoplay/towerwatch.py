"""When did a tower actually fall — measured per lane, not by counting bars.

v9.9 logged `len(our_towers)` per frame and printed LOST whenever the count dropped. That lies, and the
recorded dumps prove it: across the 9 dumped matches a tower bar reads zero and comes back **31 times in runs
shorter than 10 frames** (a troop standing on the HP bar erases it) against **8 runs that stay down** (a tower
genuinely gone). A count-based log therefore files roughly four false losses for every real one, each landing
at whatever moment a unit stood on the bar.

Three things make this honest:

1. **Lane identity, not a count.** Our princess towers sit at x=215 and x=610, theirs at the same x on the
   other row. Track each lane's bar width separately, so a fall is attributable to a lane instead of being
   inferred from a number that also moves when the detector blinks.
2. **Debounce.** A lane is declared lost only after its bar has stayed at/below TOWER_DEAD_W for DEBOUNCE
   consecutive frames (~3.6 s at the measured 1.3 s/frame). Occlusion blinks last 1-2 frames; a destroyed
   tower never comes back.
3. **Absence is a reading.** Once a lane's bar has been seen, a frame where it is missing from the detection
   list counts as width 0 — that is what a destroyed tower looks like. Before it is first seen, absence is
   ignored, so the opening frames (HUD still drawing) cannot be booked as a lost tower.

It also records what a count never could: the minimum width each lane reached. "Lost at 12 s" and "ground
down to 0 over two minutes" are different failures and were previously indistinguishable.

No device needed: unit-testable with synthetic frame sequences.
"""

TOWER_DEAD_W = 10          # bar width at/below this: destroyed, or fully occluded
DEBOUNCE = 3               # consecutive frames below the threshold before it is booked as lost
LANE_X = (215, 610)        # our princess towers (engine.TOWER_X); the midline is 412
LANE_TOL = 70              # a bar further than this from either lane centre is not a lane tower. The bars span
                           # x 174-257 and 569-652, and a damaged bar shrinks toward its LEFT edge, so the useful
                           # range is roughly 174-215 and 569-610; 70 keeps both without reaching the midline.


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

    def __init__(self, full, debounce, dead_w):
        self.full = full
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

    def lost(self):
        """Lanes that are gone for good.

        Confirmed at the END, not at confirmation time. A dark run that is still open at the last frame is a
        destroyed tower; one that closed again is an occlusion blink. The dumps contain blinks up to 9 frames
        long, so a mid-match "3 dark frames = lost" rule would still book them - this rule cannot.
        """
        return {lane: t for lane, t in self.at.items() if self._below.get(lane, 0) >= self.debounce}

    def _apply(self, lane, w, elapsed):
        w = int(w)
        self.width[lane] = w
        prev = self.min_w.get(lane)
        self.min_w[lane] = w if prev is None else min(prev, w)
        if w <= self.dead_w:
            # Date the loss when the bar FIRST went dark, not when the debounce expired: the debounce is a
            # confirmation delay, not 3.6 s of extra life. Without this every reported loss is late by DEBOUNCE.
            if self._below.get(lane, 0) == 0:
                self._dark_since[lane] = round(float(elapsed or 0.0), 1)
            self._below[lane] = self._below.get(lane, 0) + 1
        else:
            self._below[lane] = 0
            self._dark_since.pop(lane, None)
        if self._below[lane] >= self.debounce and lane not in self.at:
            self.at[lane] = self._dark_since.get(lane, round(float(elapsed or 0.0), 1))


class TowerWatch:
    """Per-lane tower HP for one match.

    `observe(state, elapsed)` once per frame; `summary()` at the end feeds the results row.
    """

    def __init__(self, full=83, debounce=DEBOUNCE, dead_w=TOWER_DEAD_W):
        self.ours = _Side(full, debounce, dead_w)
        self.theirs = _Side(full, debounce, dead_w)

    @staticmethod
    def _by_lane(bars):
        out = {}
        for b in bars or []:
            lane = lane_of(b.get("x"))
            w = b.get("w")
            if lane is None or w is None:
                continue
            out[lane] = max(out.get(lane, 0), int(w))
        return out

    def observe(self, state, elapsed):
        state = state or {}
        self.ours.update(self._by_lane(state.get("our_towers")), elapsed)
        self.theirs.update(self._by_lane(state.get("enemy_towers")), elapsed)

    def summary(self):
        o, t = self.ours, self.theirs
        lost = o.lost()
        taken = t.lost()
        return {
            "tower_hp": dict(o.width),
            "tower_hp_min": dict(o.min_w),
            "first_our_tower_lost_s": min(lost.values()) if lost else None,
            "our_towers_lost": len(lost),
            "towers_lost_at": dict(lost),
            "first_enemy_tower_taken_s": min(taken.values()) if taken else None,
            "enemy_towers_taken": len(taken),
        }
