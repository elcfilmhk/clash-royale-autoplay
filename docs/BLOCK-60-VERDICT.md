# Block 60 verdict — the upgrade did not replicate

Two 30-match blocks on the **same build, same strategy, same upgraded deck**, run back to back on 2026-12-12.
Decision rules were written down in `BLOCK-60-PREREG.md` *before* the first block's result was known.

| block | record | win rate | 95% CI | trophies |
|---|---|---|---|---|
| loop 1 (15:05–17:02) | 18W–12L | **60.0%** | 42–75% | 666 → 876 (+210) |
| loop 2 (17:03–18:36) | 15W–15L | **50.0%** | 33–67% | 876 → 1001 (+125) |
| **pooled** | **33W–27L** | **55.0%** | ≈ 42–68% | **666 → 1001 (+335)** |

Secondary, loop 2: deploys 21.5, defends 5.1, longest win streak 4, 7 starved matches, sequence
`LWWWWLWLWWLLWWLLWWLLWLWLLLWWLL`.

## Verdict against the pre-registration

- "Accept" required ≥55% **and** CI lower bound > 48%. **Not met** — pooled point estimate 55.0%, CI lower bound 42%.
- "Flat" band (45–55%) therefore applies to the pooled result. **The cards did not move the number.**
- Loop 1's 60% is best read as variance inside a ~50% arm, not as evidence of improvement. It is the same
  failure shape as the 8W–1L "89%" earlier in the week: an extreme opening that the next 30 matches erased.

## The finding that matters more than the win rate

**Trophies are net-positive at 50%.** 15W–15L produced **+125 trophies**. In this band a win is worth roughly
+30 and a loss costs roughly −13 to −21 (15 of 30 per-match deltas were unread by the meter, so the exact split is
not derivable from the log — but the account balance is unambiguous: 876 → 1001).

Consequence: **"win rate > 60%" and "climb the ladder" are not the same objective on this account.** The bot has
gained **+335 trophies today on 55% pooled**, and crossed 1000 for the first time. Optimising win rate may be the
wrong target function.

## Why the amendment loop cannot reach 60% by amending

Eight arms have now been measured (v9.6 → v9.12 + the upgrade), all landing 46.5–55%, with two apparent
breakthroughs that reverted. The common factor is not placement, elixir, opener timing, defence or card levels —
all of which have been changed and measured. It is the **input**: the hand reader flips identity on 15–75% of
frames at 1 s spacing (median ~30%), with decision margins of 0.02–0.04 against a 0.12 gate, and the enemy/threat
detector reports `threats=0` in every sampled frame.

A strategy tuned on a ~70%-correct read cannot be tuned past the read's own error. That is the loop's ceiling,
and it is why every arm converges on the same number.

## Recommendation

1. **Stop spending ladder matches on arm changes.** They are now a null experiment with a known cost.
2. **Build the hand reader properly**: harvest labelled hand states from the archived clips (616 clips already on
   disk), train a template/embedding classifier, and report identity accuracy against the 30% flip baseline
   before any further strategy work.
3. **Keep the trophy metric**, not the win-rate metric — it is the thing the account actually rewards, and it is
   moving.
