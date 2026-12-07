# Upgrade plan - owned cards only (2026-12-08)

Source of truth: `data/collection.json`, with the gold balance re-read from the lobby on 2026-12-08. The account
owns **19 cards**, has **91,805 gold**, **380 gems**, and **0 / 20 rare wildcards**. Do not plan around cards
outside this file.

## Current teams

### A: spear-giant

| card | level | copies toward next level |
|---|---:|---:|
| Giant | 6 | 1 / 20 |
| Mini P.E.K.K.A | 6 | 2 / 20 |
| Musketeer | 6 | 1 / 20 |
| Knight | 6 | 16 / 100 |
| Archers | 6 | 684 / 100 |
| Minions | 6 | 69 / 100 |
| Spear Goblins | 6 | 75 / 100 |
| Fireball | 5 | 2 / 10 |

This is the only deck ready for ladder. It is also the only deck for which we have a meaningful 30-match result:
18W-12L, Wilson 42.3-75.4%.

### B: candidate only, not ready

The best owned second-deck candidate is the existing `spawner-siege` shape:

> Goblin Hut · Giant · Knight · Musketeer · Mini P.E.K.K.A · Archers · Minions · Fireball

It has a distinct gameplan: Goblin Hut creates steady lane pressure and pulls buildings while Giant pressures the
other lane. Seven cards are already level 5-6. The blocker is **Goblin Hut at level 3**.

This is not a viable comparison deck yet. A level-3 win-condition support would be three levels below most of the
account and the current opponents. The minimum target is **Goblin Hut level 5**, which leaves the B deck at
level 5-6 with no card more than one level below A. Do not add it as a production selector or spend ladder
matches on it before that step.

## Upgrade order

### 1. Goblin Hut 3 -> 4, then re-read the counter

Goblin Hut is `65 / 2`, so the next upgrade is copy-ready. After upgrading, re-open the card and verify the next
copy requirement before spending again. If the next counter is satisfied, take **Goblin Hut 4 -> 5**. This is the
minimum change that makes B structurally viable.

### 2. Archers 6 -> 7

Archers are `684 / 100`, the only deck card confirmed copy-ready for its next level. Archers are shared by A and
B, so this upgrade preserves the deck comparison rather than tilting one side.

### 3. Request copies; do not buy progress with unowned cards

| card | level | missing copies | status |
|---|---:|---:|---|
| Spear Goblins | 6 | 25 / 100 | common; request first |
| Minions | 6 | 31 / 100 | common; request second |
| Knight | 6 | 84 / 100 | common; request third |
| Fireball | 5 | 8 / 10 | rare; **copy-blocked**, wildcards 0 / 20 |
| Mini P.E.K.K.A | 6 | 18 / 20 | rare; **copy-blocked** |
| Giant | 6 | 19 / 20 | rare; **copy-blocked** |
| Musketeer | 6 | 19 / 20 | rare; **copy-blocked** |

Use the 7-hour request window for **Spear Goblins -> Minions -> Knight**. Rare cards cannot be advanced by the
current wildcard balance. Save gold until a rare card reaches its copy requirement; the binding constraint is
copies, not the 91,805-gold balance.

### 4. After B exists

Keep all eight B cards within one level of one another where possible:

1. Fireball 5 -> 6 when it reaches `10 / 10`; do not spend gold before then.
2. Then level the shared supports: Musketeer, Mini P.E.K.K.A, Archers and Minions.
3. Giant 7 is the long-term A-team win-condition upgrade, but it is `1 / 20` and not actionable now.

## Do not spend on

The other owned cards are level 1-3 and do not enable either current team:

> Goblins · Cannon · Barbarians · Skeletons · Bomber · Arrows · Goblin Cage · Valkyrie · Battle Ram · Tombstone

They are not part of the A/B comparison. Upgrading them now would consume gold without producing a tested deck.

## Gold policy

We can afford the two actionable steps: Goblin Hut 3 -> 4 and Archers 6 -> 7, subject to the in-game price shown
at the confirmation screen. Re-read the price before every upgrade; this plan deliberately does not invent a
gold quote for steps not visible in the collection snapshot. Preserve the rest of the 91,805 gold for rare-card
copy completions, where gold is no longer the blocker once copies arrive.
