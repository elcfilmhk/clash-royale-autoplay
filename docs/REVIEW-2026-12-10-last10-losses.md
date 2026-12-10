# Last 10 losses — v9.10 block, 2026-12-10 ~20:15-21:15

Evidence: 10 recorded loss clips + the decision log for the same matches + a local Qwen4-35B read of 6 frames per
clip. The VLM cannot name cards reliably (it said Mega Knight, Goblin Gang, Tesla — none are in the deck), so its
card names are discarded; only its placement/grouping observations are used, and only where the log agrees.

## What the 10 losses look like in the log

| clip | deploys | defends | duration | elixir spent/gen | top decisions |
|---|---|---|---|---|---|
| 201542 | 23 | 4 | 173s | 113% | SUPPORT 13, CYCLE 4, LOW-CONF 4 |
| 201914 | 25 | 4 | 178s | 110% | SUPPORT 7, LOW-CONF 5, CYCLE 4 |
| 202251 | 22 | 11 | 174s | 109% | DEFEND 9, SUPPORT 7, CYCLE 4 |
| 203009 | 26 | 12 | 188s | 103% | SUPPORT 7, LOW-CONF 5, DEFEND 5 |
| 203721 | 24 | 9 | 176s | 106% | SUPPORT 8, CYCLE 5, LOW-CONF 4 |
| 204424 | 26 | 8 | — | 97% | SUPPORT 16, CYCLE 7, LOW-CONF 4 |
| 205602 | 23 | 8 | 172s | 107% | SUPPORT 8, CYCLE 4, COMBO 3 |
| 205933 | 22 | 8 | 147s | 138% | SUPPORT 5, LOW-CONF 3, DEFEND 2 |
| 210635 | 28 | 10 | 195s | 101% | SUPPORT 8, CYCLE 8, DEFEND 5 |
| 211023 | 28 | 6 | 173s | 118% | SUPPORT 10, CYCLE 8, LOW-CONF 5 |

Two patterns:

1. **SUPPORT outnumbers DEFEND in 9 of 10 losses** (one match 16 SUPPORT vs no DEFEND in the top three). The bot
   is spending its elixir on reinforcing its own units while the opponent's push walks in unanswered.
2. **Elixir spent 97-138% of what was generated.** There is never a reserve, so a defence is unaffordable exactly
   when it is needed.

## What the VLM saw (10/10 agreement)

- **GROUPING: "spread out alone"** — 10 of 10.
- **"No player units near the enemy push"** — 10 of 10 (even in matches that logged 9-12 DEFEND decisions, which
  means the defenders were placed somewhere other than where the push was).
- **"Places units in the bottom third while a threat is already deep"** — 7 of 10.

The model's recommended fixes (add a building, pull to the centre) are not actionable — the deck has no building.

## The mechanism, found in the code

DEFEND does not meet the push. In `autoplay/engine.py` §2:

```python
_lo = max(getattr(s, "defend_y_min", 800), int(t["y"]) + 20)   # never BEHIND the threat
_hi = getattr(s, "defend_y_max", 1060)
ty = max(_lo, min(_hi, int(t["y"]) + s.defend_intercept_dy))
```

`defend_y_min = 800`, so even when the threat is at y=600 the defender is placed at **y ≥ 800** — in front of our
own princess tower, 200 px behind the fight. Log median DEFEND y = **845**, min 780. That is the "no defender near
the push" the VLM reported in all ten clips, and it is a constant, not a decision.

## Three changes, in order of confidence

**E. DEFEND meets the push (highest confidence).** Lower `defend_y_min` to ~640 and place at
`threat_y + 40` instead of clamping to 800+. A defender placed at 640 vs 800 reaches a y=600 threat roughly 1 s
earlier and, more importantly, pulls it away from the tower instead of letting it connect first.
*Falsification:* median DEFEND y falls from ~845 to <720, and the tower-loss time (debounced `[towers]` lines) rises.
*Risk:* defenders placed forward are more exposed to the opponent's support; if losses deepen, revert.

**G. A reserve on SUPPORT, not CYCLE.** CYCLE already waits for 9.5 elixir, so the v9.11 reserve barely bites.
SUPPORT fires 5-16 times per match and has only a 4.0 elixir floor, which is why spend reaches 138% of generation.
Raise the SUPPORT floor to 6.0 so one defence stays affordable.
*Risk:* fewer pushes. *Measurement:* elixir spent/generated should fall from ~110% to ≤100%.

**F. The opponent model is dead.** `[opp] opp: unknown | units=0 | elixir>=0` appears in **100% of frames of
100% of matches**, wins and losses alike. Whatever it was meant to feed (opponent elixir estimate, archetype
adaptation for spell thresholds) has never run. Either repair it or delete it — right now it is instrumentation
that silently reports nothing.

## What I did not do

No code change from this review. v9.11 (B+C) is already queued and will run tonight, so E is the next arm after
it — one variable at a time is the only way the next result means anything.
