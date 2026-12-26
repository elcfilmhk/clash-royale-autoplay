# Result: v7.30 defer-minor-defence

Date: 2026-12-26

Branch: `review/v727-live-snapshot`

Read-only data:

- `2026-12-26-ladder-run11.out`: complete 30-match v7.30 block, **15W-15L**.
- `2026-12-26-ladder-run12.out`: live partial v7.30 block. It started at the supplied capture
  of 3W-4L after seven results and continued advancing during this review.

No log, live tree, recording, or device was modified.

## Verdict

The first complete v7.30 block is **15W-15L, 50.0%, Wilson 95% CI 33.2-66.8%**. One 30-match block
cannot establish a win-rate effect; the important result is mechanistic.

v7.30's deferral branch fired only in the opening. It produced **zero post-25-second PUSHes**
despite **29 logged mid-game DEFEND states at e>=5** that satisfy every visible defer gate except
finding Giant in the filtered hand. The most likely cause is the certainty filter at
`autoplay/engine.py:227-230`: an ambiguous Giant (margin below 0.12) is removed from `hand`
whenever another playable card is confident, and the defer branch at line 387 searches that
filtered `hand`.

The intended mid-game mechanism therefore did not execute. The next arm, v7.31, changes only the
defer branch's hand source so an ambiguous but ready/affordable Giant can activate it.

## First-Block Result and Mechanism

### Outcome

| Block | Results | Rate |
|---|---:|---:|
| v7.30 run11, complete | 15W-15L | 50.0% |
| v7.30 run12, live | 3W-4L at supplied capture; 3W-5L after eight results at 17:54 HKT | noisy, incomplete |

The 30-match Wilson interval is **33.2-66.8%**. This is a mechanism audit, not a promotion result.
The ladder outcome remains noisy and no comparison should be promoted from it.

### Run11 action audit

All action ratios use the 30 result-bearing matches.

| Metric | Verified |
|---|---:|
| Total PUSH | 14 |
| Deferring PUSH (`PUSH Giant after deferring minor defence`) | 3 |
| PUSH at t > 25 s | **0** |
| PUSH time range | 1.9-5.0 s |
| Opening PUSH / rate | 14/30, 46.7% |
| Literal DEFEND | 608 |
| DEFEND including `DEFEND-AIR` | 618 |
| Actions total | 864 |
| Actions excluding OPENING | 799 |
| Decisions at e>=8 | 38, all at t<=5 s |
| Decisions at e>=8 after t=5 s | **0** |
| Maximum `elixir_before` after t=5 s | 6.92 |

The supplied counts reproduce with their literal prefix convention: run11 has **608 literal
DEFEND**, not 618 including air defence.

After t=25 seconds, run11 has:

- **195** literal single-threat DEFEND states with threat bar width below 45.
- **29** of those states also have `elixir_before >= 5.0`, enough to afford Giant.

None of those 29 states deferred. The three opening deferrals occur at:

- t=1.9 s, 9.93 elixir, one threat.
- t=2.0 s, 9.93 elixir, one threat.
- t=2.1 s, 9.87 elixir, one threat.

Thus all four deferring PUSHes across the supplied run11/run12 capture were opening events, and
the mid-game event rate was zero.

Run12 is live and its action totals continue to rise. At the 17:54 HKT snapshot it had eight
results, five PUSHes, two opening deferrals, and still **zero PUSHes after 25 seconds**. The
diagnosis below uses the complete run11 block.

### Ruling out earlier branches and threat gates

The effective v7.30 strategy values are:

- `spells_enabled=False`.
- `rush_enabled=False`.
- `attack_floor_enabled=False`.
- `push_enabled=True`.
- `push_clears="our_half"`.
- `giant_max_enemy_units=1`.
- `minor_threat_width=45`.
- `defensive_posture=False`, so `_hurt` is false.
- `giant_only_when_ahead=False`.

SPELL, RUSH, and ATTACK-FLOOR therefore cannot return ahead of the defer branch. COMBO runs before
the defer branch, but a state that reaches the later normal DEFEND and logs
`DEFEND 1 threat(s) x=... w=23` necessarily did not return through COMBO.

At the defer branch:

- `threats` is the same list later used by DEFEND.
- One logged threat with w around 23 gives `_danger < 45`.
- `len(_defer_gate) == 1 <= giant_max_enemy_units`.
- `_hurt`, `giant_only_when_ahead`, and `push_enabled` do not block.

The only remaining branch-specific predicate is:

```python
_defer_giant = _pick(hand, _defer_wc, e)
```

at `autoplay/engine.py:383-388`.

### Most likely blocker: the `sure` filter removes the mid-game Giant

The hand arrives already filtered to ready, affordable cards at `engine.py:207`:

```python
playable = [h for h in hand if h.get("ready", True) and h["cost"] <= e]
```

Then lines 227-230 replace that list whenever any card is unambiguous:

```python
sure = [h for h in playable if not _is_amb(h, s)]
if sure:
    playable = sure
hand = playable
```

`_is_amb` treats margin below 0.12 as ambiguous. The observation at
`autoplay/senses.py:182-186` records each slot's margin and flag using that rule.

At e>=5, Giant's fixed cost of 5 is affordable. If Giant is present and `ready=True`, the only
way the defer branch cannot find it is:

1. Another card is non-ambiguous, so the `sure` subset is non-empty.
2. Giant has margin below 0.12 and is removed from that subset.
3. `_pick(hand, "Giant", e)` sees only the confident alternatives and returns None.

This state is deterministically reproducible:

- Giant ready, cost 5, margin **0.02**; other cards margin 0.40; e=6; one threat w=20:
  v7.30 returns `DEFEND ... -> Goblins`.
- Identical state with Giant margin **0.20**:
  v7.30 returns None and banks.

Only the margin changes. The 29 live zero-event states are therefore consistent with the code
and the known low mid-game confidence of the hand reader. If actual hands had contained Giant
independently about half the time, observing zero opportunities in 29 states would be very
unlikely; the certainty filter explains the systematic selection.

The logs do not print per-slot hand margins on decision lines, so the ambiguity assignment is the
strongest inference, not a directly logged value. The falsifiable test is v7.31: if it exposes
the pre-`sure` hand only to this branch and deferring PUSHes still do not appear in analogous
states, then the residual cause is a wrong card identity, an unready slot, or Giant not being in
the actual offered hand.

## Next Arm: v7.31

### One-variable change

v7.31 clones v7.30 and changes one new field:

- Field definition: `defer_accepts_ambiguous_wincon=True` at
  `autoplay/strategy.py:77`.
- v7.31 registry entry: `autoplay/strategy.py:1766-1781`.
- Before the certainty filter, `_decide` retains `available_hand = playable` at
  `autoplay/engine.py:210`.
- The defer branch chooses that wider hand only for its Giant lookup at
  `autoplay/engine.py:384-387`.

No other use of `hand` changes. The defensive card selection remains on the confident-filtered
hand. `available_hand` still requires `ready=True` and `cost <= e`; this arm does not invent an
unready or unaffordable play.

### Predicted mechanism

At a mid-game state with one minor threat and e>=5:

1. A low-margin but playable Giant remains visible to the defer branch.
2. The branch returns None and banks instead of immediately spending Goblins/Spear Goblins.
3. Once e reaches 9 and a support card is ready, the branch emits
   `PUSH Giant after deferring minor defence` before ordinary DEFEND.

The deterministic replay starts at e=6 with Giant margin 0.02 and emits a supported PUSH at
about 68-70 seconds. The same state on v7.30 returns DEFEND on its first call.

### Safety and risk

- Major threats (`danger >=45`) still return DEFEND.
- Two threats still fail the count gate and return DEFEND.
- No Giant, Giant unaffordable, or Giant not ready still returns DEFEND.
- The change affects only the certainty preference in the opt-in defer branch.

The principal risk is identity error: the reader may believe an ambiguous slot is Giant when its
actual card is something else. That could make the bot wait through a real minor threat without
ever owning the purported Giant. The opening evidence suggests the assignments are often usable,
but mid-game margins are lower. Tower damage, inter-decision gaps, and deploy count must be
watched. Phantom minor threats (especially w around 18 at x around 677) can also trigger
unnecessary banking.

### Falsification and pre-registered gate

Run v7.31 as the only new ladder arm at the same band. Freeze deck, level, sensing, and all other
strategy fields.

Mechanism gate:

1. In the **first 10 matches**, require at least one logged
   `PUSH Giant after deferring minor defence` at **t>25 seconds**, not merely an opening event.
2. If zero occur in 10 matches, stop the arm. That falsifies the hypothesis that the certainty
   filter was the only missing enabler, or shows that the live opportunity frequency is too low
   to make this arm useful.
3. In the first 10 matches, compare deferred states with tower losses and gaps >=10 seconds.
   Stop if mid-game deferral occurs but tower damage/deploy starvation clearly worsens without
   producing the intended push.

Outcome gate:

- Continue for the full 30-match block and pre-register the existing promotion standard:
  **>=55% win rate with Wilson 95% lower bound above 48% over two consecutive 30-match blocks**.
- Against a 44.4% baseline, 80% power at two-sided alpha 0.05 requires about **1,563 matches per
  arm** to detect +5 percentage points, **799** for +7 pp, and **392** for +10 pp. A mechanism
  event is not a win-rate promotion.

## Implementation and Tests

`v7.31` is registered as `7.31`, name `defer-ambiguous-giant`, cloned from v7.30. v7.30 and all
earlier registry entries are unchanged.

`tests/test_defer_ambiguous_v731.py` exercises the real `decide()`:

1. v7.31 differs from v7.30 only in metadata and the one new switch.
2. At e=6 with an ambiguous Giant margin 0.02 and one minor threat, v7.30 returns DEFEND while
   v7.31 returns None.
3. A quarter-second replay starting at e=6 banks through the ambiguous hand and emits a supported
   mid-game Giant PUSH at about 68-70 seconds.
4. Two threats still return DEFEND.
5. A major threat w=50 still returns DEFEND.
6. An unready Giant and an unaffordable Giant still return DEFEND.

Focused test result:

```
env -u PYTHONPATH /opt/anaconda3/bin/python3 -m pytest \
  tests/test_defer_ambiguous_v731.py tests/test_defer_minor_defence_v730.py \
  tests/test_offense_after_opening_v729.py -q
17 passed in 0.02s
```

Required full-suite result:

```
env -u PYTHONPATH /opt/anaconda3/bin/python3 -m pytest tests -q
2 failed, 267 passed, 1 skipped, 1 warning in 12.14s
```

The two failures are the known pre-existing `tests/test_collection.py` snapshot mismatches. No
data or prior strategy entry was modified to mask them.
