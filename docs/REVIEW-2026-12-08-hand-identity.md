# Review — hand-identity plan, and the open items from PR #11

Date: 2026-12-08. Reviewed against `origin/main` @ `fd1ff4b`.
Method: every number below was re-derived from the repo or measured on the device; nothing is quoted
from the plan being reviewed without checking it. Reproduce with the commands in §7.

---

## 0. Verdict in one paragraph

The plan's **shape is right and its central rule is right**: chase slot accuracy, never the confidence
percentage; do not lower `hand_gap_floor` or the 0.12 per-slot margin. Lever 3 (greyed-card templates)
is confirmed by measurement and is the cheapest real win. Lever 1 (deck-cycle tracking) is feasible and
the biggest, but the plan misses the signal that makes it exact — the **`下一張` next-card preview is on
screen and the bot does not read it**. Lever 2 (multi-frame voting) costs ~1.1 s per extra frame on this
link, which is not free. And there is a **prior bug that makes the current metric untrustworthy**: the
0.15 gate is a *sum over four slots*, so it fires as a function of how many cards you can afford, not
of how well the bot identifies them. Fix the metric before spending 20 matches on any lever, or the
20 matches cannot tell you which lever worked.

---

## 1. What the plan gets right — verified

| Claim | Status |
|---|---|
| Lowering the threshold improves the number while making the bot confidently wrong | **Correct, and already burned us.** PR #9: 40 `LOW-CONF CYCLE → Fireball` + 8 `DEFEND LOW-CONF → Fireball`, ~1.3 spells/match at 4 elixir thrown at empty ground. |
| `_RECENT` is vestigial; there is no deck-cycle state machine | **Correct.** `_RECENT` is only written when `cycle_memory > 0`, and `cycle_memory == 0` in **every** shipped build (9.1, 9.3, 9.4). It is dead code, not a partial implementation. |
| Ambiguity concentrates in greyed-out slots | **Correct, measured.** Of 48 slot-crops across the 12 eval frames, **15 are greyed** (saturation 0.0–0.4): median per-slot margin **−0.022**, versus **+0.134** for the 33 bright slots. Greyed slots are not merely ambiguous — their margin is *negative*, meaning the injected card is not even the best candidate for that slot. |
| Don't interrupt the running block | **Correct.** PID 96796, `--version 9.4 --matches 50`, up 1 h 50 m at time of writing. |

## 2. What does not hold — measured

### 2.1 "Slot accuracy 53 of 54" is not reproducible from the repo

There is no labelled slot fixture anywhere in git — not on `main`, not on any branch, not in history
(`git log --all --diff-filter=A --name-only | grep -i "hand.*label"` → empty). `tools/eval_hand_reader.py`
says so in its own docstring: *"There is no ground-truth label set for these frames, so ACCURACY is not
measured here."* The only accuracy-like number the repo can produce is the free distinctness test
(12/12 by construction, i.e. vacuous).

**So the one metric the plan says to chase is currently unmeasurable.** The first task is not a lever —
it is committing 54 labelled slot crops (± the frames they came from) so `53/54 → 58/58` means something.
54 is a strange count for a 4-slot hand (13.5 frames); state the frame set explicitly.

### 2.2 The two "gaps" in the codebase are different quantities that share one threshold

| source | formula | range on the 12 frames | says ambiguous |
|---|---|---|---|
| `engine` / `senses.read` | `sum(max(0, margin_i))` over 4 slots | 0.021 – 0.753 | **4 / 12** |
| `docs/HAND-READER.md` / `eval_hand_reader.py` | `total_score − runner_up_score` | 0.000 – 0.096 | **12 / 12** |

Same 0.15 constant applied to both. So "9/12 ambiguous" in `HAND-READER.md` and "17–29% low-confidence"
in `STATUS.md` are not the same measurement, and neither is comparable to the other. Any before/after
claim about "low-confidence share" needs to name which formula it used.

### 2.3 The 0.15 gate is, in practice, an elixir gate — this is the finding that changes the plan

`hand_gap` sums four per-slot margins. Fewer affordable cards → fewer positive margins → smaller sum →
gate fires. Measured, bucketed by number of playable (bright) slots:

```
4 playable : 0.286 0.520 0.550 0.596 0.599 0.663 0.753   gate fires 0/7
2 playable : 0.264                                        gate fires 0/1
1 playable : 0.023 0.077 0.121                            gate fires 3/3
0 playable : 0.021                                        gate fires 1/1
```

Perfect separation on 12 frames. The gate fires **exactly when the bot is poor**, not when identity is
actually uncertain. Consequences:

1. "Low-confidence decisions fell 94% → 17–29%" is largely a statement about elixir economy, not about
   the decoder. A bigger elixir surplus would "improve" it with no perception change at all — the exact
   trap the plan warns against, one level up.
2. The low-confidence path — the one that spent Fireballs — fires preferentially at low elixir, which is
   *also* when the cheapest playable card is most likely a spell. PR #9 patched the symptom (exclude
   spells); the structural cause is that this path is entered on poverty.
3. Any lever that raises identification quality will barely move this number, because at 4 playable slots
   the sum is already 0.29–0.75. **You cannot validate levers 1–3 against this metric.**

**Fix:** normalise by playable slots — `gap = sum(max(0, margin_i)) / n_playable`, threshold on that — or
gate on the *minimum* per-slot margin rather than the sum. Either is small and testable.

### 2.4 "The next card is determined by what was played" — true, but not from the deck alone

At match start the 8-card deck is shuffled; the bot knows its eight cards but **not the order of cards
5–8**. So a pure "track my own deploys" queue is only exact after one full cycle of 8 plays; before that
it has 4 candidates for each unseen draw. The plan's "identity ambiguity between resyncs goes to near
zero" is therefore true only in the second half of the match.

**The missing signal:** the game already shows the answer. The `下一張：` (next card) preview sits at
**x ≈ 95, y ≈ 1190** in the same hand band — inside the already-captured frame, outside the current
`SLOTS = [(256,1190),(396,1190),(540,1190),(676,1190)]`. Reading that one slot pins the head of the
draw queue, which makes the tracker exact from play 1 instead of play 8, and it doubles as the resync
signal after any unexpected event. This is one extra template match on a frame you already have.

Two supporting facts:
- Deploy confirmation already exists and is trustworthy enough to drive a queue: the runner credits
  `elix_spent` only when `deploy()` verifies the spend, and blocks on two consecutive no-spend deploys.
  The tracker must consume *confirmed* deploys, not attempted ones.
- The 8-card cycle also gives a free contradiction test per frame: four distinct names, and none equal to
  the preview slot's card. That is a stronger assertion than distinctness alone.

### 2.5 Multi-frame voting costs more than "cheap"

Measured on `R83W90N98RB`: `adb exec-out screencap -p` is **1.10 s ± 0.06 s** per frame (six samples);
`snap_raw()`'s raw screencap is ~0.61 s by the runner's own note. A 3–5 frame vote is therefore
**1.8–5.5 s per decision**, on matches that already run one screencap per decision over ~174 s.

The hand is static between plays, so the honest version of this lever is: **reuse frames already
captured** for consecutive decisions and vote only when the hand is unchanged (no deploy in between).
That is free. Capturing extra frames is not.

### 2.6 "70 spells on empty ground" is not in the record

PR #9's commit records `40 + 8 + 1` low-confidence deploys over the block (~1.3 spells/match). No
"70 spells" figure exists in any commit message or doc. Use the recorded numbers; an inflated motivation
number is the same class of error as an inflated accuracy number.

---

## 3. Recommended order (differs from the plan's 1 > 2 > 3)

| # | Action | Why first | Effort |
|---|---|---|---|
| **0** | Commit the labelled slot fixture (54 crops + frame ids) | Without it, §1's target metric does not exist | ~1 h manual labelling |
| **1** | Fix the gate metric (§2.3): normalise per playable slot, or gate on min margin | Until then no lever can be validated, and the "17–29%" headline is confounded with elixir | small, testable |
| **2** | Read the `下一張` preview slot + build the deck-cycle tracker seeded from it (§2.4) | Exact from play 1, resync signal included; biggest real win | the 1–2 days the plan estimates |
| **3** | Greyed/occluded template variants (§1) | Confirmed by measurement, cheap, targets the slots where margin is negative | small |
| **4** | Multi-frame voting, **reusing cached frames only** (§2.5) | Free version is worth having; the capture version is not | small |

Lever 2 as written moves to last, not second. Levers 1 and 2 in one task, as the plan proposes, is fine
— but do step 1 first or the 20-match validation reports a number that means "how poor was the bot".

### Acceptance for the validation run

- Report **per-slot accuracy on the labelled fixture** (currently unmeasurable; target ≥58/58).
- Report the low-confidence share **using the fixed formula**, and state the elixir distribution alongside
  it, so a change in economy cannot masquerade as a change in perception.
- Add one negative test per lever: tracker must desync-then-resync on a simulated misread; voting must
  not flip a correct read; greyed templates must not degrade bright-slot margins.

---

## 4. Still open from PR #11 (unchanged by this review)

1. **`counterpush` gates two behaviours.** `engine.py:380` guards both the `COMBO` (across-river, forward)
   and `SUPPORT` (behind-line) returns. v9.5 removed both, so "SUPPORT refuted" is not licensed —
   the refuted thing is the whole block. Split the flag and re-run.
2. **The elixir meter cannot read >100%.** 174 s × the generation schedule ≈ 81 elixir + 5 starting ≈ 86
   available; median 26 deploys at ~3.5 = ~91 spent. "121%/115% of generated" is an accounting artifact,
   not behaviour. Do not build "a hard elixir floor" on it until `elix_gen` reconciles with duration.
3. **SUPPORT call counts (67 vs 0) are not persisted.** `results.jsonl` stores `defends` (which does
   reproduce: 59 vs 62) but no reason tally. Persist per-reason counts.
4. **`p ≈ 1.00`** (Fisher, 6/4 vs 3/7); ~42 matches/arm for 80% power at a 60-vs-30 gap. "Refuted" is too
   strong for n=10 — "underpowered, direction against" is accurate.
5. **Trophy delta still unbounded at write time.** `runner.py:213` takes the first `±digits` token on
   screen; the `+7481` / `−2895` rows are now permanent on `main`. `_plausible_delta` protects the report,
   `abs(_dv) <= 100` protects the rating chain, but a 3-line fix + test at write time is overdue.
6. **No test for v9.5.** One assertion per defining property (`counterpush is False`; `decide()` emits no
   SUPPORT/COMBO under it).

## 5. Closed from earlier rounds

PRs #3/#4/#5/#6 (squash, doc corrections, salvage, untracking) all verified merged and consistent — 19
tests pass, `tools/test_cell_planner.py` 8/8, merge order clean.

## 6. Process note

The plan's own rule — "state the hypothesis, the test and the kill condition up front" — should apply to
the metric as well as the lever. §2.3 is a worked example: the metric was never itself validated, and it
turned out to be measuring elixir. Add "what would make this number move for the wrong reason?" to the
pre-flight checklist for every future block.

## 7. Reproduction

```
# greyed-slot vs bright-slot margins (§1, §2)
python tools/eval_hand_reader.py                 # 12/12 ambiguous by the eval formula
# the two-formula comparison and the playable-slot buckets used here were computed against
# autoplay/cards_hist.{score_matrix,assign,slot_margins} on docs/evidence/hand_eval/*.jpg
#   engine  hand_gap = sum(max(0, margin))        -> 4/12 below 0.15
#   eval    gap      = total - runner_up          -> 12/12 below 0.15
# screencap cost (§2.5): adb -s R83W90N98RB exec-out screencap -p   -> 1.10 s mean, n=6
```
