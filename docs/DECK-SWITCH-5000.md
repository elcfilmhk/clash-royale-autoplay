# Deck-switch pricing (point 3 of PLAN-5000) — 2027-01-01 22:30

Question: what meta deck can this account actually field, and what is it missing?

## Method

- `data/meta_decks.json` — 358 meta decks (keys like `HogRider`, `Log`, `IceSpirits`; `w` = sample weight).
- Owned pool used: the 19 cards in `data/collection_plan.json` + the cards seen in the Jan 1 collection
  grid and reward unlocks: **GoblinGang, HogRider, Mortar, RoyalRecruits, ThreeMusketeers, Pekka,
  SkeletonArmy, Guards, Wizard, SkeletonDragons, Rocket, InfernoTower** (31 total; the live collection read
  was 44/124 before today's 哥布林大隊 ×900 and others).
- Overlap distribution (owned of 8): 6→2 decks, 5→9, 4→45, 3→123, 2→117, 1→48, 0→14.

## Best two meta decks by overlap

| overlap | deck | missing |
|---|---|---|
| **6/8** | **Hog cycle (2.6)**: Musketeer · Knight · Cannon · HogRider · Skeletons · Fireball · **Log** · **IceSpirits** | **The Log, Ice Spirit** |
| **6/8** | **Mortar bait**: Mortar · Musketeer · Knight · Minions · Fireball · Skeletons · SkeletonBalloon · BarbLog | **SkeletonBarrel(SkeletonBalloon), BarbarianBarrel(BarbLog)** |
| 5/8 | IceGolem Hog variants (IceGolemite, HogRider, Musketeer, Cannon, Skeletons, Fireball, IceSpirits, Log) | 3 |

## The catch (from `docs/DECK-META-WINRATES.md`)

The 156,160-battle Ultimate Champion sample: **every winning deck fields evolutions and/or heroes**; decks
with none have 0 battles at ≥60 games. The 55.1 % "2.6 Hog" entry is
`cannon(evo) · fireball · hog-rider · ice-golem · ice-spirit · musketeer(hero) · skeletons(evo) · the-log`
— i.e. its win rate comes with **進化 Cannon + 進化 Skeletons + 英雄 Musketeer**.
This account's only 已進化 card is **弓箭手 (Archers)**.

## What has to be true before the switch

1. **Unlock Log + IceSpirit** (Hog path) or SkeletonBalloon + BarbLog (Mortar path). The collection screen
   shows locked cards as `解鎖於 14階競技場` / `解鎖於 15階競技場` / `尚未獲得` — the arena-lock line for Log
   and Ice Spirit must be read live (tablet is mid-block). If they are gated at 14–15階競技場 (well above
   3000), the switch is not purchasable at this trophy level.
2. **Levels/evolutions**: the 2.6 Hog win rate needs 進化 Cannon / 進化 Skeletons / 英雄 Musketeer — the CL
   track unlocks 勇者和進化卡牌 at +5 per milestone, so that is a CL climb (currently CL 261) not gold.
3. **Level the new deck's cards**: Hog Rider is already 已提升 10級 with 145/2 copies (upgrade ready — cheap),
   Knight/Cannon/Skeletons/Musketeer are already in the account at 9–10 已提升.

## Verdict / next step

- Point-3 output: the deck we can nearly field is **2.6 Hog cycle (6/8, missing Log + IceSpirit)**; second is
  **Mortar bait (6/8)**. Nothing in the 358-deck set shares ≥7 cards with this account.
- Next action when the tablet is free: read the arena-lock on The Log and Ice Spirit in 收藏, then decide
  whether the switch is reachable at 3000 trophies; if yes, queue the two unlocks and plan a deck test of
  `hog-cycle` (Hog Rider + Musketeer + Cannon + Knight + Skeletons + Fireball + the two unlocks).
