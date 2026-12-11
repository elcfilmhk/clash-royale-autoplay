"""Debounced tower timeline for a single ladder match.

`our_towers` / `enemy_towers` come from HP-bar detection, so a bar that fades or is briefly occluded
lowers the count for a read or two. A transition therefore only counts once the new count has held for
`DEBOUNCE` consecutive reads.

The instance is per-match state. It used to be a dict hanging off the Runner (which lives for a whole
block), created once with `getattr(self, "_tw", None)` — so the first match's ending counts were the
baseline for every match after it, and block 58 recorded tower events in 1 of 48 matches.
"""


class TowerTimeline:
    DEBOUNCE = 5

    def __init__(self, ours: int, theirs: int):
        self.ours = ours
        self.theirs = theirs
        self.lost_at = []
        self.taken_at = []
        self._p_ours = ours
        self._p_theirs = theirs
        self._n_ours = 0
        self._n_theirs = 0

    def update(self, ours: int, theirs: int, t: float):
        """Feed one read. Returns [(kind, t), ...] with kind "LOST" or "TOOK" for confirmed drops."""
        events = []
        self._n_ours, self._p_ours, self.ours, lost = self._step(
            ours, self.ours, self._p_ours, self._n_ours)
        for _ in range(lost):
            self.lost_at.append(round(t, 1))
            events.append(("LOST", round(t, 1)))
        self._n_theirs, self._p_theirs, self.theirs, taken = self._step(
            theirs, self.theirs, self._p_theirs, self._n_theirs)
        for _ in range(taken):
            self.taken_at.append(round(t, 1))
            events.append(("TOOK", round(t, 1)))
        return events

    def _step(self, seen, held, prev, streak):
        """Debounce one side. Returns (streak, prev, held, n_confirmed_drops)."""
        if seen == held:
            return 0, prev, held, 0
        streak = streak + 1 if seen == prev else 1
        prev = seen
        if streak >= self.DEBOUNCE and seen < held:
            return 0, prev, seen, held - seen
        return streak, prev, held, 0
