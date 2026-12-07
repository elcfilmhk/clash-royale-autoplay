# B team copy plan and upgrade execution

Date: 2026-12-08  
Device: `R83W90N98RB`  
Starting gold: **91,805**

## Copy audit

The card grid was read on-device and the targeted cards were checked again on their own stat panels:

| card | starting level | starting copies | target |
|---|---:|---:|---:|
| Goblins | 1 | 100 / 2 | 6 |
| Cannon | 1 | 200 / 2 | 6 |
| Valkyrie | 3 | 34 / 2 | 6 |
| Battle Ram | 3 | 42 / 2 | 6 |
| Musketeer | 6 | 1 / 20 | 6 |
| Archers | 6 | 684 / 100 | 6 |
| Minions | 6 | 69 / 100 | 6 |
| Spear Goblins | 6 | 75 / 100 | 6 |

The live grid did not show the externally reported 520-copy values for Cannon or Goblin Cage. The values above are
what the tablet displayed at execution time, and every level step was checked against its own card panel.

## Selected deck

**Battle Ram bridge spam**

> Battle Ram · Valkyrie · Goblins · Cannon · Musketeer · Archers · Minions · Spear Goblins

All eight cards are level 6. The deck has a distinct win condition: Battle Ram pressures buildings and creates a
counterpush with Valkyrie and Goblins. Cannon is the defensive anchor. It is not Giant beatdown with one card
swapped; it has no Giant, Fireball, Knight or Mini P.E.K.K.A.

The deliberate weakness is the lack of a spell: Fireball is level 5 and copy-blocked at `2/10`; Arrows are level 2
and cannot reach level 6 with `16/4`. The deck is playable on its own tempo terms, but building-heavy defences are
an expected bad matchup.

## Upgrade execution

Each cost below was read from the card's confirmation panel.

| card | level step | gold paid |
|---|---|---:|
| Goblins | 1 -> 2 | 5 |
| Goblins | 2 -> 3 | 20 |
| Goblins | 3 -> 4 | 50 |
| Goblins | 4 -> 5 | 150 |
| Goblins | 5 -> 6 | 400 |
| Cannon | 1 -> 2 | 5 |
| Cannon | 2 -> 3 | 20 |
| Cannon | 3 -> 4 | 50 |
| Cannon | 4 -> 5 | 150 |
| Cannon | 5 -> 6 | 400 |
| Valkyrie | 3 -> 4 | 50 |
| Valkyrie | 4 -> 5 | 150 |
| Valkyrie | 5 -> 6 | 400 |
| Battle Ram | 3 -> 4 | 50 |
| Battle Ram | 4 -> 5 | 150 |
| Battle Ram | 5 -> 6 | 400 |

**Total upgrade cost paid: 2,450 gold.**

The wallet ended at **90,905 gold**. Upgrade and collection-level animations credited 1,550 gold during the run,
so the observed ending balance is 1,550 above the arithmetic `91,805 - 2,450`.

Verified final card states:

| card | final level | copies after upgrades |
|---|---:|---:|
| Goblins | 6 | 14 / 100 |
| Cannon | 6 | 114 / 100 |
| Valkyrie | 6 | 18 / 20 |
| Battle Ram | 6 | 26 / 20 |

## A/B pilot

- A: `spear-giant`
- B: `battle-ram-bridge`
- Run 8 attended matches with each, alternating deck blocks.
- Record W-L, deploys/defends, opponent trophies, trophy delta, crowns and duration.
- Report 95% Wilson intervals.
- Eight matches per deck is a pilot only. It cannot establish a winner; a preference decision needs roughly 30
  matches per deck and an interval for the difference that excludes zero.
