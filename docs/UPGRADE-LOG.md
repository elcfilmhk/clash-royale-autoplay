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



