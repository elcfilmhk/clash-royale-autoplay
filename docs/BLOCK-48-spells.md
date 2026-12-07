# Block 48 — "I don't see you use Fireball wisely": it was never used as a spell

The observation was correct, and the cause was two defects stacked on top of each other.

## Defect 1 — spells were switched off

`spells_enabled=False` from v7.21 onward — through 8.0, 9.0 and 9.1, i.e. every build that shipped a live ladder
session. The cluster rule and the tower-finish rule never ran, so **nothing in the engine could spend a spell on a
target**. No comment or doc records why it was turned off at 7.21.

(Earlier correction: spells were ON for v7.0–7.5 and 7.11–7.20, so the first draft's claim of "off since v6.3 in
every build" was wrong. The registry shows OFF in 6.3–6.9, 7.6, 7.8–7.10, 7.21–7.26, 8.0, 9.0, 9.1.)

## Defect 2 — the only path that could spend it was the cycle

The no-repeat guard added in v7.24 chose its replacement card from `hand`, which contains spells, instead of
`troops`. So when the bot wanted "the cheap card to dump", Fireball (4) was a candidate.

Measured across recent ladder runs:

```
23  CYCLE at 5.23 elixir  -> Fireball (4)
13  CYCLE at 5.25 elixir  -> Fireball (4)
10  CYCLE at 6.01 elixir  -> Fireball (4)
 4  OPENING CYCLE at 5.25 elixir -> Fireball (4)
 ... 70+ total, every one a cycle call
```

Zero spell casts. Every Fireball in the deck's history was thrown at the enemy side as a way to churn the hand.

## Fix

- `CYCLE` now selects from `troops` only, and returns `None` if nothing but spells is playable — bank, do not waste.
- **v9.3** turns `spells_enabled` back on. Fireball fires on `>= 2 targets within cluster_px (120)` or a tower finish,
  gated at `fireball_min_elixir 8.0` so the reserve survives the defence that follows.

## Verified on the device (v9.3, 3 matches, 1W–2L)

```
t= 13.4s SPELL Fireball on 3 clustered units -> Fireball (4) @(251,615) elixir_before=9.93
t= 75.0s SPELL Fireball on 2 clustered units -> Fireball (4) @(441,754) elixir_before=9.92
t=134.5s SPELL Fireball on 2 clustered units -> Fireball (4) @(391,644) elixir_before=8.36
```

Three real spell casts in one match, at 8.4–9.9 elixir, on measured clusters. The same three matches produced
no cycle-spell at all.

## The 8-elixir bar is now the limiting factor

All three casts happened above 8.3 elixir. Below that the bot holds the spell, which is correct in principle
(it wants the reserve for defence) but means Fireball appears once or twice a match rather than whenever a cluster
forms. Lowering `fireball_min_elixir` to ~6.0 would roughly double the opportunities; that is a strategy question,
not a bug, and it has not been tested live yet.

## On swapping in Arrows

The collection is **19/123** cards (`data/collection.json`, re-measured 2026-12-07). The eight deck cards are
enumerated individually and sit at 6級 except Fireball (5級). Outside the deck, every card observed on the
collection screens carried a 1級 or 3級 badge — that is a **bound, not a census**: only a few of the remaining 11
owned cards were read one by one.

So Arrows would be a 1級 card against level 9–11 opponents — a much worse slot than a 6級 deck card and a 5級
Fireball. The cheap-spell idea
only becomes viable after Arrows is levelled; it is not a swap worth making today.
