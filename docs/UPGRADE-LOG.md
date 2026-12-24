# UPGRADE LOG

One line per purchase: date, card, level before -> after, gold cost, verified level.

## 2026-12-12 (08:00 cycle — claim + upgrade, no block)

Gold 123,758 -> 118,358 (-5,400). Gems 520 -> 520 (unchanged). King level 100 -> 105.

| card | zh | level | copies | gold | wildcards | verified |
|---|---|---|---|---|---|---|
| Mini P.E.K.K.A | 迷你皮卡 | 6 -> 7 | 16/20 -> 20/20 | 1,000 | 4 rare | 7級, dmg 519 (+47), DPS 324 (+29) |
| Fireball | 火球 | 5 -> 6 | 2/10 -> 10/10 | 400 | 8 rare | 6級, 430 dmg (+38), tower 99 (+8) |
| Knight | 騎士 | 6 -> 7 | 81/100 -> 100/100 | 1,000 | 19 common | 7級, dmg 139 (+13), DPS 115 (+10) |
| Spear Goblins | 哥布林投矛手 | 7 -> 8 | 178/200 -> 200/200 | 2,000 | 22 common | 8級, HP 100 |
| Minions | 亡靈 | 6 -> 7 | 69/100 -> 100/100 | 1,000 | 31 common | 7級, HP 158 (+14), dmg 73 (+6) |

Wildcards spent: 12 rare, 72 common. Each price was read off the card panel and confirmed in the 確認 dialog.
Remaining deck blockers after the pass: Giant 2/20, Musketeer 3/20 (rare wildcards exhausted), Lv9 card 68/800.

## 2026-12-15 (08:00 cycle — claim only, no upgrades, no block)

Gold 122,257 -> 122,857 (+600). Gems 520 -> 520 (unchanged).

Claims: shop 每日精選 free 一小袋金幣 600 gold (tile -> dialog 免費！ at 399,845 -> 已收集！). Pass free column
exhausted: lobby badge gone, pass track shows no 領取, Lucky Loop 0/20 at open. The script's `claimed: nothing
new` was a false negative on the shop (it taps the tile but not the dialog's green 免費！ button).

**No upgrades: every one of the 8 live deck cards is copy-blocked.** Live deck per collection.json (Knight,
Archers, Minions, Spear Goblins, Valkyrie, Giant, Mini P.E.K.K.A, Musketeer): Knight 7 81/100, Archers 9 88/800, Minions 7 69/100, Spear Goblins 8 178/200,
Valkyrie 6 18/20, Giant 6 2/20, Mini P.E.K.K.A 7 4/20, Musketeer 6 3/20.
`upgrade_plan.py` listed 4 copy-ready cards, but all four (Arrows, Goblin Hut, Cannon, Battle Ram) are bench
cards - not spent. Closest: Valkyrie 18/20 (2 to go), Mini P.E.K.K.A 4/20, Giant 2/20, Musketeer 3/20.

**Accident:** from the Cards tab (which today renders the 選卡對戰 draft pool, not 出戰牌組), tapping the lobby
對戰 button started matchmaking into a draft/challenge match. Force-stop + relaunch re-entered the match; second
force-stop and a ~100 s wait let it forfeit. No ladder trophies were in play (challenge mode) but the game
awarded 5 crowns, which moved Lucky Loop 0/20 -> 5/20 (no 領取 button appeared at 5/20). Never tap 對戰 from a
draft screen to "look at the deck".

## 2026-12-14 (08:00 cycle — claim only, no upgrades, no block)

Gold 119,858 -> 120,882 (+1,024). Gems 520 -> 520 (unchanged). Season: 節日大作戰, 21天8小時 left, pass free column exhausted to the current tier (badge gone), Lucky Loop 0/20.

Claims: pass tier chest 金幣 ×125; daily 資源卡 金幣 +899; event 百發百中 rows 1–2 = 弓箭手 ×20 (Archers 68/800 -> 88/800) + 弓箭手 進化碎片 4/6.

**No upgrades: every one of the 8 live deck cards is copy-blocked** (read off the 出戰牌組 grid, all 8 slots verified).

| slot | card | zh | level | copies | to next |
|---|---|---|---|---|---|
| 1 | Goblins | 哥布林 | 6 | 67/100 | 33 |
| 2 | Archers | 弓箭手 | 9 | 88/800 | 712 |
| 3 | Minions | 亡靈 | 7 | 0/200 | 200 |
| 4 | Spear Goblins | 哥布林投矛手 | 8 | 0/400 | 400 |
| 5 | Fireball | 火球 | 6 | 0/20 | 20 |
| 6 | Giant | 巨人 | 6 | 2/20 | 18 |
| 7 | Mini P.E.K.K.A | 迷你皮卡 | 7 | 0/50 | 50 |
| 8 | Musketeer | 火槍手 | 6 | 3/20 | 17 |

Closest: Goblins (33, 67%), Musketeer (17), Giant (18), Fireball (20). No gold spent — bench cards not touched.

## 2026-12-19 (08:00 cycle — claim + upgrade, no block: ladder paused by user)

Lobby gold 148,697 / gems 560 / collection level 127 at start (after dismissing the trophy-milestone modal
1060/1025/1075/1125/1175 that was sitting over the lobby — the claim script failed twice on it, claiming
"nothing new"). `claim_rewards.py` reported `claimed: nothing new` on both runs; a manual pass confirmed it:
pass banner badge 1 -> the only live claim was the 幸運循環 Lucky Loop 領取 (567,882, 20/20 crowns). Claiming it
opened the mystery-chest reveal (點擊打開 → reward) and the pass then read `你已收集所有額外獎勵`. Pass badge
gone; track sweeps showed only paid 選擇獎勵 choosers and 升級！, no green 領取. Collection level 127 -> 128.
Gold 148,697 -> 148,697 (+0), gems 560 -> 560 (+0): the Lucky Loop grant was not currency.

**Upgrade:** live deck is Goblins, Archers, Minions, Spear Goblins, Battle Ram, Valkyrie, Cannon, Musketeer
(each slot tapped to confirm). Battle Ram 野蠻人攻城槌 8級 112/100, panel price 4,000 gold -> 升級 -> 確認.
Reveal read 9級, 傷害 237 (+21), 生命值 801 (+72). Gold 148,697 -> 144,697 (−4,000), gems 560 unchanged.
Spent 4,000 of a 128,697 budget (20,000 reserve kept).

Remaining seven deck cards are copy-blocked: Musketeer 6級 16/20 (4 to go), Valkyrie 7級 44/50 (6),
Goblins 6級 75/100 (25), Cannon 7級 88/200 (112), Minions 7級 4/200 (196), Spear Goblins 8級 63/400 (337),
Archers 9級 179/800 (621). No bench card touched.

**No block — ladder paused until 2026-12-13 per user (87 matches on 2026-12-11 at 48.3%, −191 trophies).**




## 2026-12-20 (08:00 cycle — claim + upgrade, no block: ladder paused by user)

Lobby gold 150,322 / gems 560 / collection level 128 at start; the arena-unlock preview modal
(`5階競技場` / `解鎖卡牌：` / `確定` 400,1290) was up — dismissed it, then `claim_rewards.py` ran
(`claimed: nothing new`, shop `免費！` looped "without a grant" as usual). Manual pass found the real claims:
pass badge 1 = 幸運循環 Lucky Loop `領取` (568,880, 20/20 crowns) → chest sequence (點擊打開 → 閃電法術
Lightning Spell ×900 普通卡 已解鎖！) → pass then read `你已收集所有額外獎勵`. Pass badge gone; events tab
had no 領取. Shop `免費！` 一小袋金幣 two-step claim: 免費！ (170,980) → dialog 免費！ (400,840) → +600 gold,
tile flips to 已收集！.
Gold 150,322 → 150,922 (+600), gems 560 → 560 (+0). Collection level 128 → 129 (Lightning Spell unlock).

**No upgrades: all 8 live ladder-deck cards are copy-blocked** (each slot's 資訊 popup read: name, level, copies, price).
`upgrade_plan.py` is stale (gold 144,697) and lists Arrows / Goblin Hut as deck-ready — neither is in the live
deck; ignored. No bench card touched, no wildcard conversion attempted.

| slot | card | zh | level | copies | to next | price |
|---|---|---|---|---|---|---|
| 1 | Goblins | 哥布林 | 6 | 75/100 | 25 | 1000 |
| 2 | Archers | 弓箭手 | 9 | 179/800 | 621 | 8000 |
| 3 | Minions | 亡靈 | 7 | 4/200 | 196 | 2000 |
| 4 | Spear Goblins | 哥布林投矛手 | 8 | 63/400 | 337 | 4000 |
| 5 | Fireball | 火球 | 6 | 0/20 | 20 | 1000 |
| 6 | Giant | 巨人 | 6 | 5/20 | 15 | 1000 |
| 7 | Mini P.E.K.K.A | 迷你皮卡 | 7 | 0/50 | 50 | 2000 |
| 8 | Musketeer | 火槍手 | 6 | 16/20 | 4 | 1000 |

Closest: Musketeer (4 to go), Giant (15), Fireball (20), Goblins (25).

**No block — ladder paused per user (87 matches on 2026-12-11 at 48.3%, −191 trophies).**
