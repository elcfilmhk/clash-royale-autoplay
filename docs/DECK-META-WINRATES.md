# Deck win rates — reference check (2026-12-06)

Source attempted: `https://royaleapi.com/decks/popular`.
**RoyaleAPI blocks automation**: browser gets a Cloudflare interstitial, and the text proxy returns
`403 — Access blocked due to suspected automated requests (botting)`. Not scrapable.

Instead the numbers below come from **our own RoyaleAPI-derived dataset**, `IL_Replay_1115`:
**156,160 ranked battles, Ultimate Champion league, 32 parquet parts**, parsed from `payload_json`.
Baseline win rate in the sample: **53.3 %**.

## Most-played decks

| battles | win rate | deck |
|---|---|---|
| 3,791 | 56.7 % | arrows · bandit · battle-ram(evo) · electro-wizard(hero) · furnace · giant-skeleton · heal-spirit · lumberjack(evo) |
| 3,022 | 50.6 % | arrows · bomber · elite-barbarians(evo) · golem · mini-pekka(hero) · night-witch · phoenix · zap(evo) |
| 2,657 | 55.1 % | cannon(evo) · fireball · hog-rider · ice-golem · ice-spirit · musketeer(hero) · skeletons(evo) · the-log |
| 2,365 | 56.3 % | cannon · dart-goblin · goblin-barrel(evo) · ice-spirit · princess · skeleton-army(evo) · valkyrie(hero) · wall-breakers |
| 1,995 | 56.2 % | baby-dragon(evo) · balloon · barbarians · fireball · lava-hound · mega-minion(hero) · tombstone · zap(evo) |

## Highest win rate (≥150 battles)

| win rate | battles | deck |
|---|---|---|
| 65.6 % | 160 | arrows · bandit · battle-ram(evo) · electro-wizard(hero) · furnace · lumberjack(evo) · pekka · royal-ghost |
| 65.4 % | 306 | arrows · bandit · battle-ram(evo) · electro-wizard(hero) · furnace · giant-skeleton · lumberjack(evo) · mother-witch |
| 65.1 % | 209 | barbarian-barrel · cannon-cart · fireball · goblinstein · guards · minion-horde(evo) · mortar(evo) · mother-witch |
| 62.7 % | 706 | bandit · battle-ram(evo) · electro-wizard(hero) · fireball · furnace · pekka · royal-ghost(evo) · zap |
| 62.6 % | 203 | barbarian-barrel · battle-ram(evo) · elite-barbarians(evo) · giant-skeleton · mother-witch · vines · wizard(hero) · zappies |

## The finding that matters for this account

1. **Our exact deck has 0 battles in 156,160.** No deck in the sample shares **≥5 of our 8 cards**.
   Knight · Archers · Minions · Spear Goblins · Fireball · Giant · Mini P.E.K.K.A · Musketeer is not an archetype.
2. **Every single winning deck runs evolutions and/or heroes.** Decks with **no** evo/hero card and ≥60 battles: **0**.
   The dataset cannot tell us what a budget deck wins at, because nobody at Ultimate Champion plays one.
3. Cards we own, in the decks that use them, sit at the baseline:
   Giant **53.8 %** (n=5,674) · Mini P.E.K.K.A **53.5 %** (n=6,951) · Fireball **54.0 %** (n=35,937) vs **53.3 %** overall.

**Conclusion:** deck selection among the 18 cards we own is not the lever on win rate — every option is baseline.
The levers are **card levels** (we field 4–6 vs 9–11) and **evolutions** (we own none). Re-tuning the combo is
worth doing only to fix specific matchups, not to buy win rate.
