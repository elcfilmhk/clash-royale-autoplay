# Pre-registration — block 60 (2026-12-12, 30 matches)

Written **while the block is running**, before the result is known, so the analysis cannot be chosen to fit the
answer. This is the discipline the loop asks for ("amend after each block"); the amendments below were fixed in
advance.

## What is being tested

| | |
|---|---|
| deck | spear-giant, **upgraded this morning**: Knight 7, Archers 9, Minions 7, Spear Goblins 8, Fireball 6, Giant 6, Mini P.E.K.K.A 7, Musketeer 6 — **average 7.0** (was 6.6) |
| strategy | v9.12 `intercept-in-front` |
| build | `eecf83d` |
| baseline | 48.3% over 87 matches (previous four blocks: 46.7, 48.3, 50.0, 53.1) |
| target | **>55%** |

This is the first block played on a genuinely upgraded deck, so it is the first real test of the "cards" lever.

## Measurements, declared now

Primary: win rate, 95% Wilson interval.
Secondary: defends/match, deploys/match, `hand_conf` mean, LOW-CONF share, failed-tap count.
Diagnostic: per-match deploys vs defends, to detect spend spikes.

## Decision rules, fixed in advance

**If win rate ≥ 55% and CI lower bound > 48%:** accept. Keep the deck and strategy, run a confirmation block.

**If win rate 45–55%:** the cards did not move it. Do **not** add another placement rule. The next work is the hand
reader (median flip rate 30% at 1 s spacing, margins 0.02–0.04 against a 0.12 gate), because seven arms have now
been tuned on an unstable read.

**If win rate < 45%:** something regressed with the upgrades or this build. Revert to the last known-flat
configuration (`v9.12`, pre-upgrade levels are not recoverable, so instead: stop ladder play and re-measure the
reader before spending more matches).

**Regardless of result — these are the only amendments considered, and only if their trigger fires:**

1. **Spend cap** — if losses show deploys > 30 (the 34-deploy, 11-defend loss is the template), cap deploys per
   match. It would be the first rule in this project aimed at over-commitment rather than placement.
2. **Defence priority** — if defends < 5 in losses and the shutouts persist, raise defence above support in the
   decision order. (v9.5 tested "defend more" and lost, so this needs a different mechanism: earlier, not more.)
3. **NOT CONSIDERED:** lowering the ambiguity gate (tested, 42% / −110 trophies), any further placement constant
   (four tried), or elixir reserve changes (ruled out twice).

## What would make me stop rather than amend

If the block lands 45–55% again, the honest conclusion is that rule-level changes are exhausted at this reader
accuracy, and the loop's own premise — "amend after each block until >55%" — cannot be met by amending the
strategy. At that point the loop should pause until the hand reader is rebuilt, and I will say so plainly instead of
shipping an eighth arm.
