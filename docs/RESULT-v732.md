# Result and Design: v7.32 defer-until-push

Date: 2026-12-29

Branch: `review/v727-live-snapshot`

This is a new experimental registry entry only. It was not run on the ladder by this review, and
no live tree, device, adb state, log, or recording was modified.

## Why v7.32 Exists

The strongest explanation for v7.30 failing its mechanism is that the certainty filter hid
ambiguous Giants from the defer lookup. v7.31 fixes that lookup: in a mid-game state at e=5.2
with one minor threat and a playable Giant margin below 0.12, v7.31 returns None and begins to
bank.

However, v7.31 has no persistence. If the minor threat disappears before e reaches 9, the next
`decide()` call no longer enters the defer branch. The bot then falls through to SUPPORT or
CYCLE and spends the bar at the 4-4.5 elixir threshold. The measured 41 mid-game opportunities
over 57 v7.30 matches are sparse snapshots; they do not guarantee a continuously eligible
10-second window.

v7.32 is the smallest arm that turns the one-decision deferral into a banked attack.

## Exact One-Variable Change

v7.32 clones v7.31 and changes one numeric field:

- Field: `defer_hold_budget: float = 0.0` in `Strategy` at `autoplay/strategy.py:78`.
- Registry: `V732` at `autoplay/strategy.py:1785-1799`.
- Value: `V732.defer_hold_budget = 14.0`.
- Engine state: `_DEFER_BANK` at `autoplay/engine.py:10`, reset on match clock rollback at
  `autoplay/engine.py:837`.
- Latch logic: `autoplay/engine.py:375-428`.

No v7.31 or earlier registry entry changes. With the default budget of zero, v7.30/v7.31 retain
their previous one-call defer behavior.

## Mechanism

An eligible state is all of:

- deferred defence is enabled;
- Giant is playable, or ambiguous-playable under v7.31's opt-in;
- there is one threat in the push gate;
- total threat width is below 45;
- no defensive-posture suppression or push disable is active.

The first eligible state starts a 14-second per-match latch and returns None rather than DEFEND.
On subsequent calls:

1. A major threat, two threats, loss of Giant, or timeout cancels the latch and ordinary
   defence resumes.
2. If the transient minor threat disappears, the latch still returns None. This prevents
   SUPPORT/CYCLE from consuming the bank.
3. Once elixir reaches the existing 9.0 gate and the support card is affordable, the branch
   emits normal supported PUSH before the cycle rule.
4. If elixir does not reach the gate before 14 seconds, the latch clears and ordinary rules
   resume.

At 1x regeneration, the longest observed starting band of 5.0-5.2 needs about 10.6-11.2 seconds
to reach 9.0. Fourteen seconds leaves roughly 2.8-3.4 seconds of timing margin.

## Risk

- The principal risk is identity error. An ambiguous slot may look like Giant when it is another
  card; the bot can ignore a real minor threat for up to 14 seconds for a Giant that is not
  actually available.
- A phantom threat can also start the latch, causing a real push at 9 rather than a defensive
  action. The push is supported, but may be strategically unnecessary.
- The 14-second cap bounds idling, but still allows a real minor push to inflict tower damage.
- Two or more threats, threat width >=45, loss of Giant, and timeout cancel immediately. This
  preserves the v7.30 safety intent.

## Pre-Registered Gate

Run only v7.32 at the same band, freezing deck, card levels, sensing, and every non-defer
strategy field.

Mechanism gate:

1. Within the first **10 matches**, require at least one logged
   `PUSH Giant after deferring minor defence` at **t>25 seconds**.
2. Zero events in 10 matches stops the arm. That falsifies the latch as a solution, or shows the
   opportunity-to-execution conversion is too low to justify continued testing.
3. Record each latch start, cancel reason, timeout, tower-loss event, and gap >=10 seconds.
   Cancel on major/multi-threat paths must remain intact.

Outcome gate:

- If the mechanism gate passes, continue through 30 matches.
- Promote only at >=55% win rate with Wilson 95% lower bound above 48% over two consecutive
  30-match blocks.
- At a 44.4% baseline, 80% power with two-sided alpha 0.05 requires about 1,563 matches per arm
  to detect +5 percentage points, 799 for +7 pp, and 392 for +10 pp. Mechanism passage alone is
  not promotion.

## Tests

`tests/test_defer_hold_v732.py` exercises the real `decide()`:

1. v7.32 differs from v7.31 only in metadata and `defer_hold_budget`.
2. v7.31 banks once at e=6 and then selects CYCLE when the minor threat disappears.
3. v7.32 keeps the latch and returns None after the minor threat disappears.
4. A quarter-second deterministic replay with a one-frame minor threat at e=6 banks and emits a
   supported mid-game Giant PUSH at about 68-70 seconds.
5. If two threats appear while latched, v7.32 cancels the latch and returns DEFEND.
6. If a major threat appears while latched, v7.32 cancels the latch and returns DEFEND.

Focused result:

```
env -u PYTHONPATH /opt/anaconda3/bin/python3 -m pytest \
  tests/test_defer_hold_v732.py tests/test_defer_ambiguous_v731.py \
  tests/test_defer_minor_defence_v730.py tests/test_offense_after_opening_v729.py -q
23 passed in 0.03s
```

Required full-suite result:

```
env -u PYTHONPATH /opt/anaconda3/bin/python3 -m pytest tests -q
2 failed, 273 passed, 1 skipped, 1 warning in 15.55s
```

The two failures are the known pre-existing `tests/test_collection.py` snapshot mismatches. No
collection/deck snapshot or prior strategy was modified.
