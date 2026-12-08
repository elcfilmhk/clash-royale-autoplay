# Block 54 — SUPPORT-off A/B: hypothesis refuted

Date: 2026-12-08
Device: SM-X115 `R83W90N98RB`
Deck: `spear-giant` (Knight · Archers · Minions · Spear Goblins · Fireball · Giant · Mini P.E.K.K.A · Musketeer)
Build: `main` at `ae6debc` (hand decoder from raw artwork, merged as PR #10)

## What was being tested

With perception fixed (low-confidence decisions 94% -> 17-29%), the decision log became readable for the first
time. On the 10-match block it showed **SUPPORT 105 against DEFEND 63**. SUPPORT places troops behind our own line
at y=700, where they neither defend a tower nor pressure one, and it spends elixir the defence needs.

Hypothesis: SUPPORT is a net cost, so turning it off should improve results.

`counterpush` is the only switch that gates the rule, so the arm was built by cloning v9.4 and setting
`counterpush = False` (**v9.5 "no-support"**). Everything else — deck, spells, low-confidence cycle, placement —
is identical, so the comparison isolates that one rule.

## Result

Two arms, 10 matches each, same tablet, same deck, back to back.

| arm | build | record | 95% CI | SUPPORT calls | DEFEND calls | median elixir spent/generated |
|---|---|---:|---|---:|---:|---:|
| **A** | v9.4 (support on) | **6W–4L (60%)** | 31–83% | 67 | 59 | 121% |
| **B** | v9.5 (support off) | **3W–7L (30%)** | 11–60% | **0** | 62 | 115% |

The arm worked as designed: SUPPORT fired **zero** times in B, so the switch really did isolate the rule.

**The hypothesis is refuted.** Removing SUPPORT cost 30 percentage points. The intervals overlap (11–60 vs
31–83), so n=10 cannot prove a 30-point difference — but the direction is against the hypothesis, and there is no
reading of this data that supports removing the rule.

The error was mine: the case for the experiment rested on one 105-vs-63 ratio from a single 10-match block. That is
the same thin-evidence mistake this log has warned about repeatedly.

## What survived the intervention

Both arms overspend elixir: **121%** and **115%** of generated, with `learned_floor` rejecting 3–18 deploys per
match. The bot consistently wants to act more often than it can afford, in both configurations. That is the one
pattern that did not change when the rule did, so it is the better candidate for the next test.

## Data defect found in this block

The result parser stored absurd trophy deltas in arm B:

```
trophy +7481
trophy -2895
```

Those are cup counts read off the VS banner, not deltas. `autoplay/opp_tier.py` rejects values above 100 for the
strength report, but `results.jsonl` still receives them raw. The parser needs the same bound at write time.

## Verdict

- v9.4 remains the best-supported build; v9.5 is an experiment arm only and must not become the default.
- SUPPORT is exonerated. Do not remove it on the strength of a decision-ratio alone.
- Next experiment: the spend rate (a hard elixir floor before any deploy), because overspend is the pattern that
  survived.
