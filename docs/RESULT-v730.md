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

## Dec 29 Follow-up: Final v7.30 Audit and Family Verdict

### Evidence availability

At the Dec 26 review, `run11.out` was directly read and verified as a complete 30-match block;
`run12.out` was read while still in progress. By the Dec 29 follow-up, the daily directory had
rotated to only Dec 28-29 files, so the named Dec 25-26 logs could no longer be re-read.

The numbers below are therefore separated into:

- directly verified at the Dec 26 snapshot, or
- supplied for the final v7.30/run12 and comparator cohorts, with arithmetic checks performed.

No alternative copy was present under `/Users/jerryho/.hermes/cra`, and no read-only source was
modified.

### Final outcome and comparators

| Arm / cohort | Record | n | Win rate | Wilson 95% CI |
|---|---:|---:|---:|---:|
| v7.30 run11, directly verified | 15W-15L | 30 | 50.0% | 33.2-66.8% |
| v7.30 final, supplied | 11W-16L in run12 after 27 results | 27 | 40.7% | 24.5-59.0% |
| v7.30 pooled | **26W-31L** | **57** | **45.6%** | **33.4-58.4%** |
| v7.28 Dec 25-26 comparator, supplied | 196W-256L | 452 | 43.4% | 38.9-48.0% |
| v7.27 raw | 88W-118L | 206 | 42.7% | 36.2-49.5% |
| v7.29 | 85W-125L | 210 | 40.5% | 34.1-47.2% |

The pooled total, rate and Wilson interval are arithmetically correct:

```
15 + 11 = 26 wins
15 + 16 = 31 losses
26 / 57 = 45.61%
```

Two-sided Fisher tests using the supplied counts reproduce:

- v7.30 vs v7.28: **p=0.778**
- v7.30 vs v7.27: **p=0.763**
- v7.30 vs v7.29: **p=0.545**

None is significant. The apparent win-rate ordering carries no statistical separation.

### Pre-registered gate

The v7.30 gate required at least one deferring PUSH after t=25 seconds within the first 60
matches.

The measured result is **0 in 57**. Strictly, the 60-match deadline had three matches left;
stopping at 57 is an interim decision rather than the literal end of the 60-match window.
Practically, 57 matches with zero events and zero post-opening deferral opportunities firing is
enough to reject the mechanism as implemented. The distinction does not change the decision:
there is no evidence to continue v7.30.

### Mechanism verification

Directly verified from run11:

- 14 PUSHes, all at 1.9-5.0 seconds.
- 3 deferring PUSHes, all at 1.9-2.1 seconds and 9.87-9.93 elixir.
- 0 PUSHes after 25 seconds.
- 608 literal DEFEND decisions (618 including `DEFEND-AIR`).
- 195 post-25-second states with exactly one threat and w<45.
- 29 of those 195 also had e>=5.0; none deferred.
- No decision after t=5 seconds had e>=8; maximum was 6.92.

Supplied for the completed v7.30 arm:

- 26 total PUSHes in 57 matches, 0.46 per match.
- 7 deferring PUSHes, all in the opening at 1.9-2.1 seconds and 9.87-9.93 elixir.
- 0 PUSHes and 0 deferring PUSHes after 25 seconds.
- DEFEND 20.1/match, CYCLE 4.8/match, deploys 26.7/match, median duration 163 s.
- Decision `elixir_before` median 4.5; decisions at e>=8 are 4.5%, all by t=5 seconds.
- Matches with an opening push won 12/26 (46.2%); without one, 14/31 (45.2%); Fisher p=1.0.

The 7 deferring matches went **2W-5L**.

The opening-push comparison 26/58 versus v7.28's 149/452 (33.0%) yields Fisher p=0.079;
26/58 versus v7.27's 69/206 (33.5%) yields p=0.123. Neither is significant. Against v7.27's
installed v7.30 gate, the zero post-t=25 event rate is the decisive failure.

### Strategy-family verdict

#### 1. Is another threshold or cycle arm worth testing?

**No.** The pure elixir-gate family is closed:

- v7.29 raised `cycle_at` from 3 to 8, cut CYCLE from 8.1 to 1.6/match, but produced only one
  post-opening PUSH, at 125.4 seconds under 2x elixir. Zero 1x post-opening pushes.
- v7.30 changed ordering directly, but its deferral was reached only at the opening, when elixir
  was already 9.9. Mid-game elixir remained at the same 4.5 median and never reached 8.
- The opening push itself was not associated with winning: 12/26 versus 14/31, p=1.0.
- All four outcome point estimates remain in a 40.5-45.6% band with overlapping intervals and
  Fisher p>=0.55 for v7.30 against every comparator.

No further `cycle_at`, `cycle_min_elixir`, Giant threshold, wincon threshold, or support-elixir
knob should be promoted. The only remaining elixir question worth a focused test is whether an
explicit **persistence latch** can convert the 41 measured mid-game opportunities into a stored
bar. That is tested by v7.32 below; it is fundamentally different from another threshold.

The existing ATTACK-FLOOR family cannot rescue this without bundling two variables:

- v7.28/v7.30 have `attack_floor_enabled=False` at `strategy.py:94`.
- Enabling it alone uses `attack_floor_elixir=9.0`, which was never reached after t=5 seconds.
- Lowering `attack_floor_elixir` alone leaves the feature disabled.
- Changing both would violate the one-field requirement; even then, ATTACK-FLOOR returns only
  when e>=9 in the live observations, so it would behave like another opening-only branch.

Any arm built on the existing ATTACK-FLOOR fields is therefore unreachable at mid-game as a
one-field change.

#### 2. What is the binding constraint?

The strongest evidence now points to **defence quality and defensive spending**, not push-gate
frequency:

- No elixir-gate arm changed win rate significantly.
- Opening PUSH occurrence has no association with winning (p=1.0).
- DEFEND load is 20-24 decisions per match while median elixir stays around 4.5.
- The wider recording audit resolved the first fallen tower in 116/118 loss clips. Anchored to
  the pixel-confirmed collapse, only 36/97 matches whose final-20-second window contained a
  DEFEND chose the fallen lane as the modal lane (37.1%); decision-level agreement was 74/201
  (36.8%).
- The most frequent logged threat coordinate has been x~677, contributing roughly 15% of
  DEFEND decisions in v7.27 and recurring red-scenery components near y~692. The wider audit
  weakened some original clip examples, but the wrong-lane association remained.

That does not prove sensing is the only cause. It does show that pushing more is not testing the
quantity correlated with loss. The smallest useful next step is a narrow sensing/defence arm
with a primary wrong-lane or early-tower-loss metric, rather than more PUSH tuning.

The two experiments I would run instead of another threshold arm are:

1. **Reject the measured x~677 scenery fingerprint before threat routing.**
   - Exact change point: `senses.py:201-209`, immediately before a raw red bar becomes a unit,
     with a one-field opt-in `reject_phantom_x677` (default false) on the strategy passed into
     `Senses.read` at `senses.py:117`.
   - Mechanism: remove the most frequent false threat coordinate (about 15% of DEFENDs) so
     cosmetics do not outvote real lanes and consume defenders. This does not suppress a broad
     region or every stationary troop.
   - Risk: a real unit at the same coordinate and bar shape is hidden. Validate on labelled
     frames first and measure precision/recall.
   - Pre-registered gate: x~677 DEFEND share falls at least 50% over 60 matches, wrong-lane
     pixel audit improves without earlier tower loss, then the same >=55%/LB>48 two-block
     promotion standard.
   - This is defensible as an experiment, but weaker than the original claim because the audit
     corrected the t=2 example.

2. **Defend the lane of the nearest tower threat, not the largest aggregate bar width.**
   - Exact change point: `engine.py:441-449`, where `_lane_key` at line 448 currently selects
     `max(lanes, key=sum(w))`.
   - New one-field switch: `defend_nearest_first` (default false), opt-in on v7.28; v7.30/v7.31
     remain frozen.
   - Mechanism: use the deepest y value in each lane as primary, aggregate width only as a tie
     breaker. This responds to an enemy already hitting a tower before a distant accumulation.
   - Risk: a distant but larger push can become lethal while the bot answers a small unit close
     to the tower. Include a threat-width floor to avoid chasing a single weak poke.
   - Pre-registered gate: on the recorded loss clips, wrong-lane modal rate must fall from 37.1%;
     live, early LOST/TOOK and tower HP must improve before win-rate promotion. A 60-match
     telemetry-only check can reject the lane rule if modal wrong-lane does not move.

## v7.31 End-to-End Trace

The following traces the real state requested: e=5.2, one threat with w=23, Giant ready in the
offered hand with margin below 0.12, elapsed 60 s, `elixir_mult=1.0`, and no allied units across.

1. `engine.py:207` builds `playable` from ready cards whose cost is at most e. Giant cost 5
   passes at e=5.2. `engine.py:210` saves that original `available_hand`.
2. `low_confidence_cycle` is false for v7.31, so the early low-confidence return at lines 211-223
   does not run.
3. The `sure` filter at lines 227-230 removes an ambiguous Giant when another card is confident.
   This was the v7.30 failure. v7.31 line 386 selects `available_hand` for the defer lookup, so
   Giant is visible again at line 389.
4. SPELL is disabled by `spells_enabled=False`; RUSH is disabled; ATTACK-FLOOR is disabled.
   COMBO at lines 352-368 must not return. With no allied unit across (or no support available),
   it does not.
5. The defer branch at lines 373-428 requires:
   - `defer_defence_for_push=True`;
   - threats present;
   - `_danger < minor_threat_width=45` (23 passes);
   - `not _hurt` (defensive_posture is false);
   - `not giant_only_when_ahead` (false);
   - `push_enabled=True`.
6. `_defer_gate` uses `threats` because `push_clears="our_half"`; its length is 1, which passes
   `giant_max_enemy_units=1`.
7. `_pick(available_hand, "Giant", 5.2)` succeeds in v7.31.
8. The bank target is `max(6.0, 9.0 - (1.0 - 1.0)) = 9.0`; support readiness requires at most
   8.5 for a 4-cost support or 7.5 for a 3-cost support. At e=5.2, the ordinary push branch does
   not fire, and line 428 returns None. The deferral therefore **does work for this decision**.
9. There is no durable state change after line 428. On the next call, all of steps 1-8 must still
   hold while e climbs from 5.2 to 9. If the threat disappears, line 373's `threats` gate fails.
   The code then continues to SUPPORT/counterpush (line 556+), and if that does not fire, CYCLE
   at lines 674-777 fires at the 4-4.5 elixir threshold and spends the bar.
10. If the threat instead remains eligible continuously for about 10.6 seconds, v7.31 reaches
    e=9 and returns the deferring PUSH at lines 422-425. Thus v7.31 **can** fire; it is not
    structurally incapable. Its weakness is that it has no memory across a transient threat.

The live opportunity density was 41 states across 57 matches (0.72 per match), and those are
sparse decision snapshots, not evidence of 10-second continuous eligibility. The honest
probability judgement is that v7.31 may produce an event if an encountered real unit persists
while the bot ignores it, but it is not a reliable bridge from transient hand-reader states to
the banked push.

## v7.32: Latch the Deferred Bank

The next arm adds one field on v7.31:

- `defer_hold_budget=14.0` at `strategy.py:78`, with the registry change at
  `strategy.py:1785-1799`.
- A module-level per-match `_DEFER_BANK` at `engine.py:10` records the start of an eligible
  minor-threat deferral.
- The defer branch at `engine.py:373-428` now:
  1. Starts the latch on a reachable defer state.
  2. Continues returning None while elixir grows, even if the transient minor threat disappears.
  3. Emits the normal supported PUSH before the cycle rule once e reaches the gate.
  4. Cancels immediately and returns to ordinary DEFEND for a major threat, two threats, missing
     Giant, unaffordable/unready Giant, or timeout.

This is one new numeric field. `defer_hold_budget=0` preserves the exact v7.30/v7.31 behavior.

The predicted live signature is a `PUSH Giant after deferring minor defence` with t>25 seconds
and a preceding gap during which no CYCLE was deployed. The pre-registered gate is deliberately
reachable:

- with 41 qualifying states in 57 matches, ten matches should expose roughly seven opportunities;
- require at least one post-25-second deferring PUSH within the first 10 matches;
- if zero appear in ten matches, stop;
- if one appears, observe the full block and use the existing >=55%/Wilson-LB>48 two-block
  promotion rule.

The principal risk is a misidentified ambiguous Giant being held for up to 14 seconds while a
real minor unit damages a tower. Cancellation on major/multi-unit danger limits, but does not
remove, that risk.

Implementation and test evidence are recorded in
[RESULT-v732.md](RESULT-v732.md).
