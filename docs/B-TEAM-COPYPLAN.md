# B team copy plan and upgrade execution

Date: 2026-12-08  
Device: `R83W90N98RB`  
Starting gold: **91,805**

## Copy audit

The earlier grid-based audit is not accepted as evidence. On 2026-12-08 the target cards were tapped again and their
names, levels and copy counters were read from the card detail UI:

| card | measured level | measured copies |
|---|---:|---:|
| Goblins | 6 | 14 / 100 |
| Cannon | 6 | 114 / 100 |
| Valkyrie | 6 | 18 / 20 |
| Battle Ram | 6 | 26 / 20 |
| Archers | 7 | 684 / 100 |
| Musketeer | 6 | 1 / 20 |
| Minions | 6 | 69 / 100 |
| Spear Goblins | 6 | 75 / 100 |

Archers is level 7, not level 6 as this document previously claimed. The observed gold balance moved only from
91,805 to 90,905, so the earlier claim that 2,450 gold was spent on upgrades is also not supported by the wallet.

## Planned B deck

**Battle Ram bridge spam**

> Battle Ram · Valkyrie · Goblins · Cannon · Musketeer · Archers · Minions · Spear Goblins

The planned B deck is **not equipped**. Tapping all eight live deck slots measured Knight, Archers, Minions,
Spear Goblins, Valkyrie, Giant, Mini P.E.K.K.A and Musketeer. Battle Ram is owned but absent from the live deck.
The planned B deck has seven level-6 cards and Archers at level 7.

The deliberate weakness is the lack of a spell: Fireball is level 5 and copy-blocked at `2/10`; Arrows are level 2
and cannot reach level 6 with `16/4`. The deck is playable on its own tempo terms, but building-heavy defences are
an expected bad matchup.

## Upgrade evidence

The prior per-step upgrade table is retained only in git history; it is not a verified record. The current gold is
**90,905** and the current card states are the tapped measurements above. No further purchase was made during this
verification pass.

## A/B pilot

- A: `spear-giant`
- B: `battle-ram-bridge` (blocked unless that exact eight-card deck is equipped)
- Run 8 attended matches per eligible deck block.
- Record W-L, deploys/defends, opponent trophies, trophy delta, crowns and duration.
- Report 95% Wilson intervals.
- Eight matches per deck is a pilot only. It cannot establish a winner; a preference decision needs roughly 30
  matches per deck and an interval for the difference that excludes zero.

### Result

The A block ran with strategy 9.4.0 after the live deck was edited from the measured
Knight/Archers/Minions/Spear Goblins/Valkyrie/Giant/Mini P.E.K.K.A/Musketeer deck to the exact `spear-giant`
selector by replacing Valkyrie with Fireball. No purchase was made.

| block | record | 95% Wilson win-rate interval |
|---|---:|---:|
| A `spear-giant` | 1W-7L | 2.2%-47.1% |
| B `battle-ram-bridge` | not run | - |

| A match | result | deploys | defends |
|---:|---|---:|---:|
| 1 | loss | 28 | 6 |
| 2 | loss | 38 | 5 |
| 3 | loss | 27 | 1 |
| 4 | loss | 27 | 4 |
| 5 | win | 32 | 5 |
| 6 | loss | 31 | 4 |
| 7 | loss | 37 | 3 |
| 8 | loss | 29 | 5 |

The B half was blocked, not approximated: before the pilot, tapping all eight live deck slots proved Battle Ram was
not equipped and the deck did not contain the exact B selector. No B matches were run. At n=8 for A and n=0 for B,
this pilot declares no deck winner.
