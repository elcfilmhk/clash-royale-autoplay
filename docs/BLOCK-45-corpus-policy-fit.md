# Block 45 — fitting a policy from the 155,706-battle corpus

Requested path: learn "when to hold / when to commit" from the replay corpus.

## The fit falsified the hypothesis it was meant to test

| metric | wins | losses |
|---|---|---|
| plays / min | **8.33** | **8.23** |
| median gap between plays | 4.0 s | 4.0 s |
| share of plays landing alone (±3 s) | 0.49 | 0.49 |
| combo rate (tank → another card ≤5 s) | 0.444 | 0.452 |
| defence lag (opponent play → our play) | 2.70 s | 2.75 s |
| median first play | 10.75 s | 10.70 s |

**Aggregate behaviour does not separate winners from losers in this corpus.** Every rate/tempo/rhythm feature is
identical to two decimal places. That is why v7.23–v7.26 (which all tuned exactly those things) landed in the same
35–50 % band: the signal was never there.

## What the corpus does give

1. **Placements.** Per-card modal tile for winning teams, with the measured orientation (team = TOP half: 86.3 % of
   team plays at y<16, opponent 13.3 %). Giant/Mini P.E.K.K.A → left lane at the river (192,781); Musketeer and
   Archers → centre back (419,1166)/(381,1166); Knight/Minions → right lane (608,781)/(683,781); Fireball → past the
   river (608,561). Written to `data/policy_il.json`.
2. **The 1-crown habit.** Of 83,045 wins: **58,263 are 1-crown (70 %)**, 10,347 are 2-crown, 14,435 are 3-crown.
   Winning at this level is usually taking one tower and holding it.

## Result of shipping both (v8.0): 1W–5L

Corpus placements + one-crown hold did **not** improve the win rate. Two candidate reasons, both testable:
- the one-crown hold hands the opponent tempo the moment we take a tower, and this bot cannot defend a 1-0 for
  three minutes (its defence is the weak half of its play);
- the placements are marginal in practice: modal share is only 0.06–0.14 per card, so "the" fitted tile is a weak
  average, not a rule.

## Honest conclusion

A **simple policy fitted from aggregate features cannot be built from this corpus** — there is no signal at that
granularity. The remaining path is a per-state model (our tower HP, their tower HP, elixir, opponent deck archetype,
unit positions → action), which needs a simulator to evaluate instead of burning ladder time, and is a multi-day
build, not an afternoon parameter sweep.

**Best ladder result still stands at streak 4** (v7.24, 7W–7L).
