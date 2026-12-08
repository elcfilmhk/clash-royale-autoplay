# Block 55 — implementing the hand-identity review (2026-12-08)

Source: `docs/REVIEW-2026-12-08-hand-identity.md` on branch `docs/review-hand-identity`.

## The finding that changes the story

The review re-derived the decoder metric and found that `hand_gap` was the **sum of four per-slot margins**
compared against one constant. Measured on 12 frames it separates perfectly by **how many cards were
affordable**:

```
4 playable : 0.286 0.520 0.550 0.596 0.599 0.663 0.753   gate fires 0/7
1 playable : 0.023 0.077 0.121                           gate fires 3/3
```

So the headline I have been quoting — "low-confidence fell 94% -> 17-29%" — is **partly an elixir statistic**,
not purely a perception one. A richer economy would move it with no decoder change. That is the same trap the
project has been warning about, one level up: the metric was never itself validated.

## Implemented here

| item | what changed | test |
|---|---|---|
| **Gate metric** | `hand_gap_mode` (default `"mean"`): sum of margins divided by the playable count, so identical per-slot margins give the same decision regardless of elixir. Floor for the mean scale is 0.12, matching the per-slot `amb` threshold. `"sum"` reproduces the old behaviour for comparison. | `tests/test_hand_gap_metric.py`: scale invariance; the old formula calls four 0.05 margins "confident" because they add to 0.20 — the confound, pinned |
| **Trophy delta** | Bounded at **write** time (`abs(delta) > 100 -> None`). `+7481` / `-2895` were stored permanently; `opp_tier` only protected the report. | source assertion on `read_result` |
| **v9.5 provenance** | Test that the arm exists, has `counterpush is False`, and is not the default. | `test_v95_is_a_registered_experiment_arm` |
| **`下一張` preview** | Read from the same frame at `PREVIEW_SLOT = (95, 1190)` and exposed as `state["next_card"]`. **Read, not trusted**: on the one saved frame it returns margin 0.065, below the 0.12 bar, because the preview is dimmed like an unaffordable card. | value is exposed and bounded — deliberately not an accuracy claim |

81 tests pass.

## Corrections to claims made earlier in this log

1. **"Low-confidence 94% -> 17-29%"** is confounded with affordability (above). Any future before/after must
   name the formula, and the elixir distribution must be reported alongside it.
2. **"70 spells on empty ground"** is not in the record. PR #9's commit records **40 + 8 + 1** low-confidence
   deploys (~1.3 spells/match). The larger number was mine and was inflated.
3. **"53/54 slot accuracy"** is not reproducible: there is no labelled fixture in git, and
   `tools/eval_hand_reader.py` says so in its own docstring. The target metric does not currently exist.
4. **"SUPPORT refuted"** is too strong twice over: `counterpush` gates **both** COMBO and SUPPORT, so v9.5
   removed the whole block, not one rule; and at n=10 the comparison is underpowered (Fisher p ≈ 1.0;
   ~42 matches/arm would be needed for 80% power at a 60-vs-30 gap). "Underpowered, direction against" is the
   accurate wording.
5. **"121%/115% of elixir generated"** is an accounting artifact: 174 s of generation plus the starting bar is
   ~86 elixir available, and 26 deploys at ~3.5 elixir is ~91 spent. `elix_gen` does not reconcile with
   duration, so no "hard elixir floor" should be built on that figure yet.

## Still open (in the review's order)

0. **Commit a labelled slot fixture** (54 crops + frame ids) — without it the accuracy target is unmeasurable.
1. **Deck-cycle tracker seeded from `下一張`** — exact from play 1 instead of play 9, and the resync signal
   after any unexpected event. The preview read added here is the input it needs, but the preview itself must
   first be made readable (dimmed-card templates).
2. **Greyed/occluded template variants** — confirmed by measurement: greyed slots have a *negative* median
   margin (-0.022) versus +0.134 for bright slots. This is the cheapest real win and it also unblocks the
   preview.
3. **Multi-frame voting reusing cached frames only** — `screencap` costs 1.10 s ± 0.06 s per frame on this
   link, so capturing extra frames is not free; voting over frames already taken is.
4. **Per-reason decision counts** persisted to `results.jsonl` (SUPPORT 67 vs 0 is currently not in the data).

## Attempted and reverted: greyed-card normalisation

The review's cheapest lever (§1/§3: greyed slots have median margin **-0.022** vs **+0.134** bright) was tried as
a query-side fix: detect a dimmed crop by mean HSV saturation below 55, then brighten and re-saturate it towards
the bright template before feature extraction, so no second template set is needed.

**It broke a passing frame.** `one_ready.png` went from `[Giant, Musketeer, Spear Goblins, Archers]` to
`[Giant, Knight, Spear Goblins, Musketeer]` — two identities swapped. Brightening a *partially* greyed hand
pushes the remaining dim cards past their bright neighbours.

Reverted; 81 tests pass. This is the exact failure the review predicts for un-calibrated levers: without the
labelled fixture, a kink that helps one frame and breaks another cannot be distinguished from noise. The lever
stays open, but it needs the fixture (and probably per-slot gating: normalise only when *every* playable slot is
greyed, not when a mixed hand contains one).
