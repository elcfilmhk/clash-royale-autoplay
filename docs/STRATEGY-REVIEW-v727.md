# Strategy Review: v7.27 defend-in-front

Date: 2026-12-24

Branch: `review/v727-live-snapshot`

Scope: ladder decision logic for the spear-giant deck at roughly 1300-1400 trophies. This review
does not change v7.27 or any earlier registry entry, and it does not touch the live bot, device,
adb, or files outside this repository.

## Verdict

v7.27's defence-placement change moved its intended placement metric, but there is no win-rate
evidence that it improved ladder performance. The more important ladder defects are:

1. Sensing misclassifies scenery and thin/stationary unit bars as towers, after which the decision
   engine spends elixir defending a phantom or wrong lane.
2. The live strategy has an elixir-rule contradiction: it cycles at 3-5.5 elixir at 1x while the
   win-condition hold cannot begin until 6.5 and cannot reach the 9.0 Giant gate inside its
   4.0-second budget. As a result, all 69 logged `PUSH` decisions occur in the opening.

One controlled offence arm, v7.29, was added. It changes only `cycle_at` on the live v7.27 base.
It is an experiment, not a promoted replacement.

Result update (2026-12-26): v7.29 scored 85W-125L (40.5%, n=210) and produced only one
post-opening PUSH. `cycle_at=8.0` alone did not work; the ladder rolled back to v7.28. See
[RESULT-v729.md](RESULT-v729.md). v7.30 then went 15W-15L while deferring only in the opening;
the hand certainty filter masked mid-game Giant. See [RESULT-v730.md](RESULT-v730.md) and v7.31.

Update (2026-12-29): v7.30 finished 26W-31L with zero mid-game deferrals and closes the pure
elixir-gate family. v7.31 removes the ambiguity blocker but lacks persistence. The next arm,
v7.32, latches the bank until the supported push. See [RESULT-v732.md](RESULT-v732.md).

## A. Evidence Verification

### Result counts and significance

The seven v7.27 files named in the request contain 210 match headers. Four have no `RESULT` line,
leaving 206 result-bearing matches.

| Cohort | Record | Win rate | Wilson 95% CI |
|---|---:|---:|---:|
| v7.27, all result-bearing matches | 88W-118L, n=206 | 42.7% | 36.2-49.5% |
| v7.27, after removing `duration_s < 60` | 87W-113L, n=200 | 43.5% | 36.8-50.4% |
| v7.23, all completed Dec 22-23 logs | 200W-287L, n=487 | 41.1% | 36.8-45.5% |
| v7.23, series-start trophies 1300-1400 | 185W-262L, n=447 | 41.4% | 36.9-46.0% |
| Prior v7.23 cohort | 151W-214L, n=365 | 41.4% | 36.4-46.5% |

The stated `87W-113L` is reproducible only after dropping six rows with `duration_s < 60` from
`runs/results.jsonl`: five losses and one win. The raw result-line count is `88W-118L`. The prior
report does not disclose the duration filter.

The exact prior v7.23 count `151W-214L, n=365` occurs at the 365th match in the 1300-1400
series-start cohort, in `2026-12-23-ladder-run14.out`. Later logs contain more v7.23 matches, so
this tuple is an older, undocumented slice rather than the aggregate of all v7.23 files now
present. Its win rate and Fisher test against cleaned v7.27 reproduce: 41.4% vs 43.5%,
two-sided Fisher `p=0.656`, rounding to `p=0.66`. Against all completed v7.23 logs the test is
`p=0.736`. In both cases the result is a null read.

### Decision counts

Over the 206 result-bearing v7.27 matches:

| Decision prefix | Total | Per match |
|---|---:|---:|
| `DEFEND` (literal prefix) | 3124 | 15.17 |
| `DEFEND` plus 35 `DEFEND-AIR` lines | 3159 | 15.33 |
| `CYCLE` | 1667 | 8.09 |
| `OPENING` | 492 | 2.39 |
| `COMBO` | 152 | 0.74 |
| `SUPPORT` | 82 | 0.40 |
| `PUSH` | 69 | 0.33 |

The requested rounded values reproduce when `DEFEND-AIR` is excluded from the DEFEND denominator.
If all defensive branches are counted, DEFEND is 15.33 rather than 15.2.

`137/206` (67.1%) result-bearing matches have zero PUSH. All 69 PUSH decisions have `0.33` per
match, occur one per pushing match, and range from 1.7 to 2.3 seconds with median 2.0 seconds.
None occurs after 25 seconds. This claim is exact.

### Sensing

The log-verifiable frequency claims reproduce:

- v7.27: 489 `x=677` decisions out of 3237 defensive decision lines across the seven files,
  15.1%.
- v7.23 on Dec 23: 478 out of 3877, 12.3%. Pooled Dec 22-23 raises the denominator to 8689 and
  gives 1059/8689, 12.2%, so the stated v7.23 ratio is Dec 23-only.

The direct frame observations in the request cannot be rechecked from this snapshot:
`runs/videos/` is not present. Specifically, the claim that 8/24 sampled clips defended the wrong
lane, the exact `(762,1053)` static bars, and the concrete `(175,732,w=18,h=3)` missed bar are
clip-level observations, not derivable from decision logs.

Recordings follow-up (read-only external files, 2026-12-24): the clips were subsequently audited
at full resolution in
[STRATEGY-REVIEW-v727-recordings.md](STRATEGY-REVIEW-v727-recordings.md). That audit corrects the
`064853` phantom timestamp and does not reproduce the claimed t=6 `h=3` left-lane bar. It confirms
the right-lane DEFEND choices and left tower collapse, resolves the first fallen tower in 116 of
118 loss clips, and finds 45/94 modal lane agreement before the logged loss (36/97, 37.1%, when
anchored to the pixel-confirmed disappearance). The king-tower-area bars recur but are outside
the unit y-band and cannot enter `threats`.

The defect mechanisms are visible in code, however:

- `autoplay/senses.py:201-205` sends every `h <= 3` bar to `towers`.
- `autoplay/senses.py:193-209` sends any bar within 10 px of a bar in the immediately preceding
  frame to `towers`, without checking whether it is a tower-sized bar or an attacker standing
  still while hitting a tower.

Those rules agree with the reported missed real bar and disappearance of stationary attackers.
They also leave persistent scenery able to enter `threats` when its previous-frame match breaks.

### Defence load

For the 206 result-bearing v7.27 matches:

- DEFEND, including `DEFEND-AIR`: 15.33 per match.
- `LOST`: 262 towers, 1.27 per match.
- `TOOK`: 22 towers, 0.11 per match.

The v7.23 `TOOK = 0.42` reproduces on the older 365-match cohort: 155/365 = 0.425. On all
completed v7.23 Dec 22-23 logs, TOOK is 215/487 = 0.44, so the rounded comparison is
device/log-cohort dependent but the qualitative collapse from 0.42-0.44 to 0.11 remains.

## B. Decision Path and Why PUSH Stops

### Active rule order

In v7.27 the active cascade is:

1. Spell cluster rule: disabled because `spells_enabled=False`.
2. RUSH: disabled because `rush_enabled=False`.
3. ATTACK-FLOOR: disabled because `attack_floor_enabled=False`.
4. COMBO over a minor threat when an allied unit is already across the river.
5. DEFEND, whenever `threats` is non-empty and `defence_enabled=True`.
6. Spawner: disabled because `spawner_card=""`.
7. SUPPORT / counterpush.
8. Finish with spell: inactive because spells are disabled.
9. PUSH.
10. PRESSURE: disabled because `bridge_push_at=0.0`.
11. Hold and CYCLE.

Therefore any accepted DEFEND returns before PUSH can be considered. Any accepted SUPPORT also
returns before PUSH.

### PUSH predicates

At `autoplay/engine.py:545-589`, a PUSH requires all of:

- `push_enabled=True`.
- The configured win-condition card, Giant, is in the affordable hand.
- `push_ok=True`. v7.27 is not opt-in to `giant_only_when_ahead` or `defensive_posture`, so this
  does not block it.
- Elixir at least `_giant_min`. At 1x this is
  `max(6.0, giant_min_elixir - (m2 - 1.0)) = 9.0`.
- The v7.22 support requirement passes. With `push_needs_support_elixir=True`, the check is
  `e >= 5.0 + cheapest_support_cost - 0.5`, or automatically true when no support card is in
  hand. For a 3- or 4-cost support this is 7.5 or 8.5, so the 9.0 push threshold already
  dominates it. It does not add a new post-opening blocker.
- `len(gate_units) <= giant_max_enemy_units`. Because `push_clears="our_half"`, `gate_units` is
  `threats`; because `giant_max_enemy_units=1`, at most one detected threat in our half passes
  the gate.

The hand is a prerequisite, not the root cause. If Giant is in the opening four, the t=2 bar at
roughly 9.9 elixir can PUSH. If it is not, the low cycle gate rotates cards while spending the
bar, so Giant later arrives with insufficient elixir. The logged 69/206 opening PUSH rate (33.5%)
is consistent with opening hand and gate eligibility, but the change request asks why PUSH
continues not to fire after the opening. That is answered by the elixir/hold and defence-priority
structure below.

### CYCLE and the unreachable hold

At 1x, `autoplay/engine.py:609-613` computes:

```
threshold = max(cycle_at / elixir_mult, cheapest_troop_cost + 0.5)
          = max(3.0, cheapest_troop_cost + 0.5)
```

That is 3.0 for a 2-cost cheapest troop, 3.5 for 3, 4.5 for 4, and 5.5 even when Giant is the
only affordable troop candidate. During the opening, lines 617-621 lower the threshold further
to the cheapest card cost. Thus opening play is aggressive, while the first 20 seconds also
suppress the win-condition hold (`not _opening` at line 639).

After the opening, lines 630-666 try to hold for the Giant. The hold's needed level is:

```
wc_need = max(wincon_min_elixir, Giant_cost)
        = max(9.0, 5.0) = 9.0
```

The v7.22 support calculation does not raise it above 9.0 for a 3- or 4-cost support. The hold
condition at lines 663-665 requires all of:

- `e >= wc_need - 2.5`, i.e. at least 6.5 elixir.
- `e < 9.0`.
- Giant is in hand.
- The elapsed hold is under 4.0 seconds.

But the enclosing CYCLE block is entered at 3.0-5.5. On each normal threshold crossing the bar is
below 6.5, the condition fails, `_HOLD["start"]` is immediately cleared at line 666, and CYCLE
spends the bar. The hold therefore never gets a chance to start.

Even if a hold began at exactly 6.5, 1x elixir gains only `4.0 / 2.8 = 1.43` elixir in its
budget, reaching about 7.93 rather than 9.0. The hold would release and CYCLE again. This was
already visible in the generic `tools/push_starvation.py` arithmetic for v9.12.

The deterministic replay added in `tests/test_offense_after_opening_v729.py` uses the real
eight-card rotation and `engine.decide()` at 1x on an empty board. v7.27 produces one PUSH, at
t=0, and no later PUSH in 180 seconds. The sole post-opening decisions are CYCLE and OPENING
cycles. This proves the hand, threat gate, and sensor defects are not required to produce the
starvation; the cycle/hold contradiction alone is sufficient.

### Threat gate and defence priority

The second blocker is independent and makes the live condition worse:

- In the 760 periodic `[sense]` lines from the 206 result-bearing v7.27 matches, 242 (31.8%) show
  `threats >= 2`.
- 157/206 matches (76.2%) have at least one sampled state with two or more threats.
- 196/206 matches (95.1%) have at least one sampled state with a positive threat count.

Two threats fail `giant_max_enemy_units=1` directly. Even one threat prevents a bank in practice
because DEFEND is earlier in the cascade and spends the available elixir. The x=677 phantom and
the incomplete sensing rules therefore do not just waste one defence card: they can keep the
defence branch hot, remove the post-opening bar that V729 would otherwise hold, and keep the
gate closed.

### Attribution

| Suspected cause | Finding |
|---|---|
| Elixir gate | Necessary and primary. A 9.0 PUSH threshold cannot be reached when CYCLE drains every 3.0-5.5. |
| Hold window below eligibility | Primary implementation defect. The hold cannot open until 6.5 while cycling begins two to three elixirs earlier; its 4 s budget is also too short for 6.5 -> 9.0. |
| Threat gate | Secondary but substantial. It fails in 31.8% of sampled sense states and 76.2% of matches, and DEFEND outranks PUSH even when the count gate passes. |
| Hand | Opportunity limiter, not the root cause. Giant must be in hand, but an empty board with normal rotation still gives no post-opening PUSH on v7.27. |

## C. Ranked Recommendations

### Sample-size basis

For equal independent arms, two-sided alpha 0.05 and 80% power at the v7.27 baseline of 43.5%:

| True improvement | Matches per arm |
|---:|---:|
| +3 pp | about 4,316 |
| +5 pp | about 1,559 |
| +7 pp | about 797 |
| +10 pp | about 391 |

Those are formal win-rate sample sizes. Mechanistic metrics such as post-opening PUSH rate,
wrong-lane rate, and deployments per minute should be checked after 60-200 matches, but they do
not replace the win-rate sample. A 30-match block is 52 per arm short of detecting a +5 pp effect.
Each arm below changes one rule or one field relative to the named baseline. Do not stack them.

### 1. Isolate cycle_at=8.0 to restore post-opening offence (implemented as v7.29)

**Outcome:** v7.29 completed seven 30-match blocks at 85W-125L (40.5%, Wilson 34.1-47.2%).
CYCLE fell from 8.1 to 1.6 per match and DEFEND rose to 18.4, but 65/66 PUSHes were opening
PUSHes and only one occurred after 25 seconds (at 125.4 s under 2x elixir). Neither the supplied
Fisher p-values nor the archived comparators show a significant difference, but the requested
mechanism failed and the point estimate was below v7.28. The live ladder rolled back to v7.28;
see [RESULT-v729.md](RESULT-v729.md) for the verified audit and the v7.30 follow-up arm.

- Exact change: `autoplay/strategy.py:1733-1740`; clone live v7.27 and change
  `cycle_at` from 3.0 to 8.0. It is one strategy field.
- Mechanism: at 1x, CYCLE now waits until 8.0. The existing 4.0-second hold starts immediately
  and gains the final 1.0 elixir in 2.8 seconds, so PUSH can fire at 9.0 when Giant is in hand
  and no defence has priority. The opening threshold at `engine.py:620-621` overrides
  `cycle_at`, preserving opening tempo.
- Predicted signal: post-25-second PUSH count rises from 0; `TOOK` rises from 0.11; total
  non-defence deploy rate stays within roughly 15% of v7.27.
- Risk: fewer cheap cycles and more banking outside the opening. `cycle_at / elixir_mult` still
  falls to 4.0 in 2x and 2.67 in 3x, so post-opening reaches revolve around 1x and this arm is
  not an overtime fix. Threats still outrank PUSH.
- Sample: +5 pp needs about 1,559 matches per arm. Stop the arm on its deploy/idle guardrails
  before treating a small 30-match win-rate block as evidence.

### 2. Reject the measured static scenery bars as a dedicated sensing arm

- Exact change: before the tower demotion at `autoplay/senses.py:201-209`, reject raw enemy bars
  matching the static scenery fingerprints calibrated on the tablet frames, including the
  x about 677/y about 693 bar and the persistent bar near `(762,1053)`. Use a narrow spatial and
  width/height match, not a rule that discards every stationary attacker.
- Mechanism: removes the single most frequent defensive coordinate, 489/3237 v7.27 defensive
  decisions (15.1%), reducing wasted defenders and preventing phantom threats from keeping the
  PUSH count gate closed.
- Risk: a real enemy under the same footprint is suppressed. The exact coordinates and sizes
  must first be checked for precision on labelled frames across both lanes and tower states.
- Sample: this is the clearest wrong-lane hypothesis, but its causal win-rate effect is unmeasured.
  Budget about 1,559 matches per arm for +5 pp after an offline precision/recall audit.

### 3. Retain thin and stationary enemy unit bars instead of promoting them to towers

- Exact change: `autoplay/senses.py:201-209`, classify plausible enemy unit bars in
  `UNIT_Y0..UNIT_Y1` and a narrow 18-40 px width before the `h <= 3` and `still_there` tower
  branches. Tower classification should rely on the tower rows in `classify_towers`, not on
  whether an enemy stopped moving.
- Mechanism: a real h=3 attacking unit stays a threat and is not lost for one frame or
  permanently while stationary. This directly targets the measured case that DEFEND chose the
  wrong lane while the real push was omitted.
- Risk: narrow trim or static scenery becomes a phantom unit if the separate artifact rejection
  above is not ready. The code defect is present, but the recordings follow-up did not reproduce
  the claimed h=3 real bar in its named clip, so prevalence remains unproven.
- Sample: because this arm is uncertain and can add noise, pre-register +3 pp and budget about
  4,316 matches per arm. Validate on raw labelled frames before a ladder run.

### 4. Place scarce win-condition pushes closer to the bridge

- Exact change: after v7.29 is measured, clone it as a separate arm and change the one field
  `giant_target_y` from 950 to 754. `autoplay/engine.py:577-578` already derives the target from
  `giant_target[0]` plus `giant_target_y`.
- Mechanism: the live opening PUSH starts behind our own princess tower at y=950, so the Giant
  takes most of the match to reach the bridge. Moving the scarce PUSH to the river increases
  pressure and conversion without changing its frequency.
- Risk: an exposed opening Giant can be surrounded and feed a counterpush. Earlier v9.8 changed
  several other fields and is not clean evidence for this placement alone.
- Sample: this is secondary to frequency; pre-register +3 pp, about 4,316 matches per arm.

### 5. Only after v7.29, isolate the one-threat clearance gate

- Exact change: clone v7.29 as a separate arm and change only `giant_max_enemy_units` from 1 to 2
  in `strategy.py`; `push_clears` stays `"our_half"`.
- Mechanism: admits a PUSH while two detections remain in our half. The observed 242/760 sampled
  states at two or more threats would otherwise keep failing the gate even after elixir becomes
  reachable.
- Risk: detections include scenery and duplicate bars, not true units. This change can make the
  bot push into a real double-unit defence and is unsafe before sensor precision improves.
- Sample: pre-register +3 pp, about 4,316 matches per arm. First measure whether v7.29 removes
  the elixir rejection; do not combine the gate change with v7.29.

### Changes not to bundle

- Do not raise `wincon_hold_budget` alone. At cycle_at 3.0 the hold condition never opens, so
  the larger budget is dead code.
- Do not lower `giant_min_elixir` alone. CYCLE still spends the bar before the lower threshold.
- Do not use v7.28's `cycle_min_elixir=4.0` as an offence fix. At 1x it raises the cycle threshold
  only to 4.0, still below the hold's 6.5 start. It remains a defence-reserve experiment and its
  last 85 rows in `runs/results.jsonl` are 32W-53L (37.6%), well short of a promotion signal.

## D. Implemented Arm and Tests

The confident, narrowly scoped change was implemented as registry entry `7.29`
(`cycle-at-eight`) in `autoplay/strategy.py:1721-1740`. It clones v7.27 and changes only
`cycle_at`. No v7.27 or earlier entry was edited, and sensing/placement were not bundled.

`tests/test_offense_after_opening_v729.py` pins:

1. Only `version`, `name`, `notes`, and `cycle_at` differ from v7.27.
2. A deterministic real-engine replay gives v7.27 one opening PUSH and no post-opening PUSH.
3. The same replay gives v7.29 a post-25-second Giant PUSH.
4. The opening CYCLE decision is unchanged.
5. DEFEND still outranks the bank when a threat is present.

Focused result:

```
env -u PYTHONPATH /opt/anaconda3/bin/python3 -m pytest \
  tests/test_offense_after_opening_v729.py -q
5 passed in 0.01s
```

Required full-suite result:

```
env -u PYTHONPATH /opt/anaconda3/bin/python3 -m pytest tests -q
2 failed, 255 passed, 1 skipped, 1 warning in 12.23s
```

Both failures are pre-existing snapshot-data inconsistencies in untouched files:

- `tests/test_collection.py::test_collection_deck_snapshots_agree` expects owned count to start
  with `19/124`, while `data/collection.json` records `26/124`.
- `tests/test_collection.py::test_battle_ram_bridge_levels_match_owned_cards_and_selectable`
  expects Battle Ram 6, Valkyrie 6, and Cannon 6 from `data/decks.json`, while the collection
  snapshot records levels 9, 7, and 7 for those cards.

The 0.12 warning is the existing `test_hand_gap_metric.py` warning about the mean-scale cap.
No data or unrelated code was changed to hide these failures.

## E. Next Experiment Order

1. **Completed:** v7.29 did not produce 1x post-opening PUSH and was rolled back. v7.30 fixed that
   ordering in the opening but the ambiguity filter hid Giant from the mid-game defer lookup.
   v7.31 changes only that lookup. See [RESULT-v729.md](RESULT-v729.md) and
   [RESULT-v730.md](RESULT-v730.md).
2. In parallel offline, label raw frames for the two sensing defects. The clips are not in this
   snapshot, so no frame-based fix was guessed or implemented here.
3. If v7.29's mechanism works but threats still suppress it, test static rejection and thin-bar
   retention as separate sensing arms before loosening `giant_max_enemy_units`.
4. Test bridge placement as its own one-field arm after v7.29. Do not promote based on a
   single 30-match block.

## Recordings Amendment

The independent full-resolution clip audit and corrected wrong-lane rates are in
[STRATEGY-REVIEW-v727-recordings.md](STRATEGY-REVIEW-v727-recordings.md).
