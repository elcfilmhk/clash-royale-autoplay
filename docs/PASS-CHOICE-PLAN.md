# Pass `選擇獎勵` — decision strategy aligned to the upgrade plan

Written 2026-12-06 against the March 2026 pass rework. Sources: Supercell support (皇室通行券, 幸運循環),
Supercell 2026-03 release notes, and trophycoach's Pass Royale guide.

## What the choice panel actually is

- Supercell: *"皇室通行券獎勵之路上有一些特定里程碑，會讓您在多項獎勵中進行選擇，您可以選擇自己心儀的那一項。
  即使您尚未達到領取特定獎勵所需的競技場等級，依然可以選擇它！但只有在您升至符合條件的競技場後，才能使用該獎勵。"*
- **The first choice tier offers 4 options; every other choice tier offers 2** (March 2026 rework).
- **The choice is yours and it is free** on the free track. The panel that appears on the *orange/paid* side
  (`選擇獎勵` with padlocks, `透過皇室通行券解鎖！`) is the paid track — never take that one.
- **Arena-gating affects usability, not choice.** You can pick something you cannot use yet, so a pick that is
  locked by arena is a wasted pick for this account (Arena 3).

## The upgrade plan it has to serve

Deck (`current-ladder`) and what actually blocks each card:

| card | rarity | state | what unblocks it |
|---|---|---|---|
| Mini P.E.K.K.A | rare | **9/10** | **1 rare copy** |
| Fireball | rare | 3/4 | 1 rare copy |
| Musketeer | rare | 5/10 | rare copies |
| Giant | rare | 5 → needs copies | rare copies |
| Knight | common | 13/50 | common copies |
| Archers | common | 12/10 → ready | gold |
| Minions | common | 36/20 → ready | gold |
| Spear Goblins | common | 4/20 | common copies |

Binding constraint: **copies, not gold** (74,649 gold idle). Therefore the choice ladder is:

## Priority ladder (apply top-down, take the first that exists)

| # | pick | why |
|---|---|---|
| **P0** | **稀有魔法外卡 (Rare Wildcard)** | converts to *any* rare: closes Mini P.E.K.K.A 9/10, Fireball 3/4, Musketeer and Giant. Highest marginal value by far |
| **P1** | **普通魔法外卡 (Common Wildcard)** | closes Knight 13/50, Spear Goblins 4/20 |
| **P2** | specific rare **deck** card, in this order: **Mini P.E.K.K.A > Fireball > Musketeer > Giant** | direct copies on the win-condition and its support |
| **P3** | specific common **deck** card: **Knight > Spear Goblins** | the two commons still short |
| **P4** | 金幣箱 / gold | only counts when the target card is copy-complete (Archers, Minions are) — then gold is the gate |
| **P5** | 魔法幸運寶箱 (chest) | random, but can contain wildcards; take over cosmetics |
| **P6** | 魔法碎片 / 勇者幣 | progression currencies, not deck progress |
| **P7** | 戰旗 / 表情 / 皇家塔造型 / 卡等提升藥水 | **never** while any P0–P4 option is on offer |

### Hard rules

1. **Never pick an off-deck card**, however rare or shiny — it does not move the ladder.
2. **Never pick an arena-locked reward** at Arena 3; you would hold an unusable item until Arena 4+.
3. **If only cosmetics are offered, take the chest** — it is the only option with deck value.
4. **Two-option tiers:** apply the ladder; if both are P3-or-worse, prefer the one matching the *fewest copies to go*
   (Mini P.E.K.K.A 1 copy beats Musketeer 5 copies).
5. **Choice tiers are one-time per season.** Record which tier gave which pick in `runs/rewards.log` so the
   strategy can be reviewed next season instead of re-derived.

## How it maps onto the run

1. Claim free chests first (left column). A chest may itself deliver copies and shift the priority — recompute.
2. When a choice panel appears **on the free/blue side**, pick by the ladder above.
3. If the panel is padlocked / says `透過皇室通行券解鎖` → it is the paid track: press BACK, claim nothing.
4. Log `tier, options seen, pick, reason` to `runs/rewards.log`.

## 幸運循環 (Lucky Loop) — the remaining "39"

Supercell: after the reward track is completed, **Lucky Loop** opens extra milestones — **all days elapsed in the
season unlock at once** (finish on day 15 → 15 milestones unlock immediately), one 魔法幸運寶箱 per milestone, then
**1 per day**. So a pass that shows `已完成獎勵之路` still legitimately owes Lucky Loop chests, and its counter
(`17/20` observed) is *milestones reached*, not a claim count.

**Priority: those chests are P5 by definition and should be claimed before any choice tier is spent**, because a
chest can drop wildcards and change what the next choice should be.
