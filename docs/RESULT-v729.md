# Result: v7.29 cycle-at-eight

Date: 2026-12-26

Branch: `review/v727-live-snapshot`

Data: read-only `2026-12-25-ladder-run9.out` through `run14.out` and
`2026-12-26-ladder-run1.out`. All seven files report `strategy v7.29.0 (cycle-at-eight)` and
contain 30 result-bearing matches each.

No ladder state, live tree, recording, or device was modified by this review.

## Verdict

v7.29 was a negative ladder result and a clear mechanistic falsification of the hypothesis that
raising `cycle_at` alone would restore post-opening Giant pushes.

- Verified record: **85W-125L, 40.5%, n=210**, Wilson 95% CI **34.1-47.2%**.
- Of 66 PUSH decisions, **65 were opening pushes** and only **one** occurred after 25 seconds
  (at 125.4 s, under the 2x elixir threshold).
- Raising `cycle_at` from 3.0 to 8.0 removed most CYCLE decisions: **8.09 -> 1.61 per match**.
  It did not restore 1x post-opening pushes because DEFEND still spent the bar first.
- Against the comparison win rates, the observed drop is **not statistically significant**:
  Fisher `p=0.376` against the supplied v7.28 cohort and `p=0.549` against duration-cleaned
  v7.27. Those tests do not prove v7.29 is worse, but they provide no evidence that it is better.
  The point estimate is below v7.28 and v7.27, and the advertised mechanism failed.
- Rolling the live ladder back to v7.28, the current best point estimate and current historical
  control, was therefore the conservative decision.

The next arm should stop tuning `cycle_at`. v7.30 tests the interaction directly: with Giant in
hand, defer DEFEND for one minor threat, bank to the existing supported push gate, and issue PUSH
before DEFEND when ready.

## A. Outcome Verification

### Block results

| File | Wins | Losses | Result |
|---|---:|---:|---:|
| `2026-12-25-ladder-run9.out` | 15 | 15 | 50.0% |
| `2026-12-25-ladder-run10.out` | 11 | 19 | 36.7% |
| `2026-12-25-ladder-run11.out` | 13 | 17 | 43.3% |
| `2026-12-25-ladder-run12.out` | 10 | 20 | 33.3% |
| `2026-12-25-ladder-run13.out` | 12 | 18 | 40.0% |
| `2026-12-25-ladder-run14.out` | 11 | 19 | 36.7% |
| `2026-12-26-ladder-run1.out` | 13 | 17 | 43.3% |
| **Pooled** | **85** | **125** | **40.5%** |

The pooled Wilson 95% interval is **34.1-47.2%**. Every block matches the number supplied in
the request.

### Comparable arms

The supplied comparison table contains one internal discrepancy. `150W + 188L = 338`, not 339,
and `150/338 = 44.4%`, while `150/339 = 44.2%`. No chronological prefix or whole-block subset of
the archived v7.28 files produced `150W-188L`. The exact v7.28 tuple therefore could not be
independently reproduced.

| Arm and cohort | Record | n | Win rate | Wilson 95% CI |
|---|---:|---:|---:|---:|
| v7.29, verified | 85W-125L | 210 | 40.5% | 34.1-47.2% |
| v7.28, as supplied | 150W-188L | **stated 339; sums to 338** | 44.4% only with n=338 | 39.2-49.7% at n=338 |
| v7.28, stable archived cohort before v7.29 | 125W-167L | 292 | 42.8% | 37.3-48.5% |
| v7.27, duration-cleaned cohort | 87W-113L | 200 | 43.5% | 36.8-50.4% |
| v7.27, raw result-bearing logs | 88W-118L | 206 | 42.7% | 36.2-49.5% |
| v7.23, Dec 25 run1 | 12W-17L | 29 | 41.4% | 25.5-59.3% |

The v7.28 stable cohort is the complete pre-v7.29 run: Dec 24 runs6-8 plus Dec 25 runs2-8.
The logs were live at review time, so the resumed v7.28 tail is not used as a fixed comparison.

### Fisher tests

| Comparison | Fisher p, two-sided |
|---|---:|
| v7.29 vs supplied v7.28 `[150,188]` | **0.376** |
| v7.29 vs archived pre-v7.29 v7.28 `[125,167]` | **0.647** |
| v7.29 vs duration-cleaned v7.27 `[87,113]` | **0.549** |
| v7.29 vs raw v7.27 `[88,118]` | **0.691** |
| Supplied v7.28 `[150,188]` vs duration-cleaned v7.27 `[87,113]` | **0.858** |
| v7.29 vs v7.23 run1 `[12,17]` | **1.000** |

The three supplied values `0.376`, `0.549`, and `0.858` are arithmetically correct for the counts
entered, including the internally inconsistent v7.28 row. None is significant at alpha 0.05.

### Live rollback note

At the initial request, live state was reported as v7.28 PID 94200 with run6 at 5W-7L. Logs are
live and advanced during this review. At capture time **2026-12-26 11:34 HKT**:

- `2026-12-26-ladder-run6.out` had 30 results, **14W-16L**, v7.28.
- `2026-12-26-ladder-run7.out` was still being written: 19 headers, 18 results, **7W-11L**.
- The live ladder process was PID **13881**, still `--version 7.28`; PID 94200 was absent.

This stale-tail difference does not affect the closed seven-block v7.29 result.

## B. Mechanism Audit

### Verified metrics

All ratios below divide action counts by result-bearing matches.

| Metric | v7.29 | v7.27 raw | Archived v7.28 pre-v7.29 |
|---|---:|---:|---:|
| Matches | 210 | 206 | 292 |
| PUSH total / per match | 66 / 0.31 | 69 / 0.33 | 103 / 0.35 |
| PUSH at t > 25 s | 1 | 0 | 2 |
| Opening PUSH / opening rate | 65 / 31.0% | 69 / 33.5% | 101 / 34.6% |
| Zero-PUSH matches | 144/210, 68.6% | 137/206, 66.5% | 189/292, 64.7% |
| CYCLE per match | 1.61 | 8.09 | 5.12 |
| DEFEND literal per match | 18.37 | 15.17 | 22.12 |
| DEFEND including `DEFEND-AIR` | 18.56 | 15.33 | 22.28 |
| OPENING CYCLE per match | 2.59 | 2.39 | 2.06 |
| COMBO per match | 1.20 | 0.74 | 0.63 |
| SUPPORT per match | 0.40 | 0.40 | 0.33 |
| Confirmed deploys per match | 24.62 | 27.75 | 27.00 |
| Median match duration | 148 s (n=178) | 163 s (n=170) | 164.5 s (n=236) |
| Median inter-decision gap | 4.4 s | 5.0 s | 4.2 s |
| Gaps >= 10 s | 579/4972, 11.65% | 475/5415, 8.77% | 537/8696, 6.18% |
| Decision `elixir_before` median | 4.46 | 4.45 | 4.46 |
| Mean match-reported spend | 119.2% | 117.4% | 121.3% |
| Mean match-reported cap leak | 1.66% | 1.60% | 1.54% |

The supplied v7.28 mechanism values, `CYCLE 5.9`, `DEFEND 23.9`, median gap `3.9`, and
`>=10 s = 5%`, were not exactly reproduced from any stable archived v7.28 cohort. The complete
pre-v7.29 cohort is close in the expected direction, and the resumed live tail is even closer on
some idle figures, but it is still moving and cannot serve as a closed comparator. The v7.29 and
v7.27 columns reproduce exactly.

The requested `PUSH 66 total` and `only 1 at t>25 s` are both correct. The requested description
that the OPENING-push rate is `66/210 = 31%` double-counts the late push: there are **65 opening
PUSHes (31.0%)** and **66 total (31.4%)**.

Spent-percentage wording matters. Mean match-reported spend is 119.2%. Summed spent divided by
summed generated is **115.4%**, because matches have unequal generated elixir. The
reported spend figure is the mean of each match's report percentage.

### Elixir and PUSH timing

- PUSH times have minimum 1.7 s, median 2.0 s, maximum 125.4 s.
- The single late PUSH was run14 match15 at t=125.4 s with `elixir_before=9.15`. At elapsed time
  over 120 s, the engine recognises 2x elixir, so `giant_min_elixir=9.0` scales to 8.0. That PUSH
  occurred under the late-game rate reduction, not from a successful 1x hold from 8 to 9.
- In all 210 matches, the per-match maximum logged `elixir_before` occurs within 3 seconds of the
  opening. Values are mostly 9.9 (173), 9.2 (20), 10.0 (6), 9.6 (4), with a few lower sensor
  readings; "9.9 in every match" is too literal. The substantive point is that maxima are
  opening readings, not mid-match banks.
- After 25 seconds there are eight v7.29 decisions with `elixir_before >= 8`: six DEFEND,
  one CYCLE at 8.36, and the late PUSH at 9.15. The logs cannot prove whether the silent hold
  block ran between decisions, but they show that every attempted high-elixir window except one
  serialised into DEFEND or CYCLE before a 1x PUSH could occur.

### Interpretation

v7.29 achieved the narrow input change it was designed to make: CYCLE fell by 80% and inter-decision
idle gaps lengthened. That was not the binding constraint. DEFEND remained ahead of PUSH, and
DEFEND-first decisions at roughly 3.5-5.5 elixir continued to spend the bar before it reached the
opening-only 9-elixir gate. The result falsifies "cycle_at is the main blocker" and supports
the review's later reading: attack DEFEND-first drain or PUSH priority directly.

## C. Next Arm Design on v7.28

### Ranked one-variable candidates

1. **`defer_defence_for_push: False -> True` on v7.28 (implemented as v7.30).**
   - Exact line: new strategy field at `autoplay/strategy.py:76`, opt-in branch at
     `autoplay/engine.py:368-401`, enabled at `autoplay/strategy.py:1755-1762`.
   - Mechanism: if Giant is affordable and in hand, and the incoming danger is one minor threat
     (`len(threats) <= 1`, total bar width `< minor_threat_width=45`), the engine returns no
     action while banking instead of accepting DEFEND. At the unchanged 9-elixir and support
     gates it emits PUSH before reaching the defence branch. Major threats, two detected units,
     missing Giant, low-health posture, and disabled push still defend normally.
   - Predicted signal: logged `PUSH ... after deferring minor defence` in the mid-game, including
     at 1x; DEFEND per match falls from the low-20s only while PUSH rises; matched analysis shows
     the extra pushes emerge after deferred events rather than at the opening.
   - Risk: the bot may let a real minor unit hit a tower for the 8.4-11.2 seconds needed to bank
     from 5-6 to 9. The x=677 phantom is also a minor detection, so the arm can deliberately push
     in response to scenery. A poorly timed bank can expose the tower or leave the Giant facing a
     counterpush.
   - Falsified if no trace `PUSH after deferring minor defence` appears in the first 60 matches,
     or if the deterministic replay fails to bank and PUSH while real `decide()` is unchanged.
     A live win-rate increase without the trace would also reject the proposed mechanism.
   - Sample: formal +5 pp detection relative to 44.4% needs about **1,563 matches per arm**;
     +7 pp needs about 799; +10 pp about 392.

2. **`defence_max_cost: 4 -> 3` on v7.28.**
   - Exact lines: field `autoplay/strategy.py:80`, filtered in `autoplay/engine.py:473-475`.
   - Mechanism: 17.5% of archived pre-v7.29 v7.28 defences cost 4 (Mini P.E.K.K.A or fallback Musketeer).
     Refusing cost-4 defenders makes the bot answer those threats with a 2- or 3-cost card, saving
     roughly 1-2 elixir on those events and leaving a larger bar after the defence.
   - Risk: Mini P.E.K.K.A is the best tank answer in this deck. Replacing it can lose the trade
     and cause more tower damage; `CYCLE` can still spend any preserved elixir at 4.
   - Falsified if cost-4 defence frequency does not fall, preserved elixir is simply consumed by
     extra CYCLEs, or post-opening PUSH does not increase.
   - Sample: +3 pp is a realistic modest target and needs about **4,330 matches per arm**.

3. **`giant_min_elixir: 9.0 -> 7.0` alone on v7.28.**
   - Exact lines: field `autoplay/strategy.py:15`, used at `autoplay/engine.py:608` and `623`.
   - Mechanism: at 1x it lowers the nominal Giant gate from 9 to 7. The v7.22 support gate at
     `engine.py:618-622` still requires 7.5-8.5 depending on the cheapest support card in hand,
     so the effective reduction is only to 7.5-8.5 (and 6.5-7.5 in 2x).
   - Risk: DEFEND still runs first. v7.29 had six mid-game decisions at 8.36-8.52 elixir and all
     six chose DEFEND. Lowering the final threshold does not let the bot reach that threshold
     under a sustained defensive drain. It also emits earlier Giants with less conversion margin.
   - Falsified if mid-game PUSH does not increase at 1x, or new pushes are immediately traded
     without a reduced post-loss tower rate.
   - Sample: low prior; pre-register a mechanism gate after 60 matches. A win-rate read still
     needs about **4,330** per arm for +3 pp or **1,563** for +5 pp.

4. **`defend_only_when_tower_threatened: False -> True` on v7.28.**
   - Exact lines: field `autoplay/strategy.py:77`; gate at `autoplay/engine.py:405-411` with the
     existing `defend_threat_y=760`.
   - Mechanism: ignore only threats in the y=700-760 strip and continue through lower rules.
     It reduces early defence actions without editing the defence branch itself.
   - Risk: v7.28 deploys around 8% of defences at target y=780, the proxy for this earliest band.
     It is too narrow to create a 9-elixir bank; lower rules can still CYCLE at 4 and spend it.
   - Falsified if skipped DEFENDs are mostly followed by CYCLE, or if PUSH after 25 seconds does
     not increase.
   - Sample: about **4,330/arm for +3 pp**, with an early mechanism gate.

5. **`giant_max_enemy_units: 1 -> 2` on v7.28.**
   - Exact lines: field `autoplay/strategy.py:16`, gate `autoplay/engine.py:611` and `623-624`.
   - Mechanism: tolerate two detected threats in our half instead of one.
   - Risk: it attacks a gate that is secondary to elixir; lowering threat clearance without
     fixing drain can make pushes walk into defenders. Detections include scenery and duplicates.
   - Falsified if no elixir-eligible PUSH appears, or push frequency rises only by sending Giants
     into two-unit counterpushes.
   - Sample: about **4,330/arm for +3 pp**.

6. **`wincon_min_elixir` or `wincon_hold_budget` alone.**
   - Exact lines: `autoplay/strategy.py:49-54`, hold at `autoplay/engine.py:680-707`.
   - Mechanism: lower hold target or let it run longer so Giant can reach the ordinary gate.
   - Risk: v7.28 starts CYCLE at 4 while the hold only opens at `wincon_min_elixir - 2.5`.
     Lowering `wincon_min_elixir` does not move PUSH; extending the budget does not start the
     hold. Neither overrides DEFEND-first priority. v7.29 directly tested the cycle/threshold
     half of this family and failed to produce a 1x post-opening push.
   - Falsified by any replay showing no mid-game PUSH, which is expected from current ordering.
   - Not recommended as the next arm.

7. **`max_defends_per_min` alone, or defence placement/lane.**
   - `max_defends_per_min` is dormant because `engine.py:878` only enters the rate block when
     `max_deploys_per_min` is non-zero; changing it alone is a no-op. A new defence cooldown would
     require new engine semantics. More importantly, returning None after selecting a defence
     does not allow PUSH; it only creates more idling unless priority is changed.
   - v7.27 already tested defence-in-front geometry: the intended placement metric moved but
     win rate did not. Wrong-lane placement is primarily a sensing/path issue. Do not spend the
     next arm on another placement constant.

### Implemented v7.30

v7.30 is a clone of v7.28 with exactly one behavioral field changed:
`defer_defence_for_push=True`. It does not change v7.29 or any earlier registry entry.

The arm deliberately uses the existing supported 9-elixir PUSH rules, not an unsupported
opening threshold. It asks a clean causal question: if one minor threat is allowed to wait while
the bot banks, can DEFEND-first drain be bypassed without breaking major-threat defence?

Follow-up result: v7.30's first 30-match block was 15W-15L, but its deferral fired only in the
opening and never in 29 eligible e>=5 mid-game DEFEND states. See
[RESULT-v730.md](RESULT-v730.md) for the diagnosis and v7.31.

## D. Tests and Pre-Registration

### Unit tests

`tests/test_defer_minor_defence_v730.py` exercises the real `decide()`:

1. v7.30 differs from v7.28 in only the new one-field switch and metadata.
2. At 6 elixir against one minor threat, v7.28 immediately returns DEFEND while v7.30 returns
   None and banks.
3. A quarter-second real-engine replay starting at 6 elixir banks until approximately 68-70 s
   match time and then emits a supported mid-game `PUSH Giant`.
4. Major threat width 50 still gets DEFEND.
5. Two enemy threats still get DEFEND.
6. No Giant in hand still gets DEFEND.

Focused test result:

```
env -u PYTHONPATH /opt/anaconda3/bin/python3 -m pytest \
  tests/test_defer_minor_defence_v730.py tests/test_offense_after_opening_v729.py -q
11 passed in 0.02s
```

Required full-suite result:

```
env -u PYTHONPATH /opt/anaconda3/bin/python3 -m pytest tests -q
2 failed, 261 passed, 1 skipped, 1 warning in 12.29s
```

The two failures are the known pre-existing `tests/test_collection.py` snapshot mismatches
(owned count 26 versus 19 and three Battle Ram deck levels). No data or prior strategy entries
were changed to mask them.

### Pre-registered promotion rule

Run only v7.30 on the ladder at the same band. Freeze sensing, card levels, deck, cycle fields,
and all other strategy fields. A block is 30 matches.

Before promotion, require both mechanism and outcome:

1. In the first 60 matches, at least one logged `PUSH ... after deferring minor defence` occurs
   after t=25 seconds. Zero such events falsifies the wiring or live opportunity and stops the arm.
2. Track DEFEND, deploy rate, inter-decision gaps >=10 seconds, post-25-second PUSH, and tower
   losses. Stop for harm if the 60-match Wilson 95% upper bound is below the v7.28 baseline
   (about 42.8-44.4%) or if tower-loss rate worsens without increased mid-game PUSH.
3. The existing promotion standard remains: **at least 55% win rate with Wilson 95% lower bound
   above 48% over two consecutive 30-match blocks**.
4. If effects are smaller, do not promote on noisy 30-match swings. At a 44.4% baseline and
   two-sided alpha 0.05 with 80% power, detecting +5 percentage points needs about **1,563
   matches per arm**; +7 pp needs about **799 per arm**; +10 pp needs about **392 per arm**.
   At a 42.8% verified archived baseline, the corresponding approximate sample sizes are 1,555,
   796, and 391 per arm.
