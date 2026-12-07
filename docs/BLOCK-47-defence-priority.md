# Block 47 — "make defence win the priority race": measured, and rejected

Proposal: when a threat is on our side, DEFEND should displace SUPPORT/CYCLE instead of falling through to them.
Basis was block 46: a 46-deploy loss fired SUPPORT 16 times against 3 DEFEND calls.

## What the per-match counts actually show

| # | result | DEFEND | SUPPORT | deploys |
|---|---|---|---|---|
| 1 | loss | 3 | 13 | 37 |
| 2 | win | 5 | 6 | 32 |
| 3 | loss | 5 | 8 | 34 |
| 4 | loss | 5 | 18 | 46 |
| 5 | **win** | **15** | 9 | 49 |
| 6 | loss | 6 | 1 | 15 |
| 7 | loss | **13** | 8 | 41 |
| 8 | loss | 6 | 22 | 58 |
| 9 | loss | 8 | 13 | 46 |
| 10 | **win** | 8 | 17 | 55 |
| 11 | loss | 3 | 3 | 15 |
| 12 | loss | 6 | 14 | 54 |

The SUPPORT-heavy losses are real (13/3, 18/5, 22/6, 14/6), **but they are not separable from the wins**: match 10
won with 17 SUPPORT against 8 DEFEND, and match 7 lost with 13 DEFEND against 8 SUPPORT. The ratio does not
discriminate, which is the same result the 155k-battle corpus gave for every aggregate behavioural feature.

## Worse, the proposed gate is close to dead code

Implementing it exposed why: the defence block returns a defender whenever *any* troop is affordable, including a
2-cost Spear Goblins. So "threat present and no defender available" almost never happens - the bot always finds a
body to send. A gate on that condition fires rarely enough to be untestable without contriving a hand that cannot
occur in the deck.

## Also found: the opponent model reports nothing

Every sample in this run:

```
[opp] opp: unknown | units=0      (52 of 52 samples, 12 matches)
```

The opponent tracker never sees an enemy unit. `state["threats"]` is populated from elsewhere (DEFEND fires 83
times across the run), so matches still get defended - but the model that is supposed to supply archetype, unit
count and elixir is reporting zeros. That is a detection gap worth chasing before any further policy work.

## Kept from this block

`runner.run_series` now prints a run-level signal:

```
[!] defence-starved: 6 defends in 173s (threshold 8) - the threat gate is not winning the priority race
```

and writes `duration_s` into `results.jsonl`, so a starved match is visible at the moment it happens instead of
being inferred from a loss.

## Conclusion

Defence-priority is not the lever. The per-match counts do not separate wins from losses, and the mechanism the fix
assumed (fall-through to SUPPORT because no defender is affordable) does not occur in practice.
