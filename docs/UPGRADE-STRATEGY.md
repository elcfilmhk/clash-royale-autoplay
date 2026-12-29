# Upgrade strategy — review and executed passes

## The rule this file now follows

Deck levels are the lever, not gold. The evidence: the 2026-12-28/29 pass (every deck card raised to
8–10) was followed by **17W–11L** and **18W–12L** blocks, after four consecutive blocks at 33–40 %.
Both are n=30 reads, so they are two consistent observations, not proof — but no other change in the
campaign produced that jump.

**Spend order (unchanged, now with measured costs):**

1. **Rares first** — a rare level costs 20–200 copies, a common level 400–1,600. The closest bar wins.
2. **Rare deck cards** over off-deck rares.
3. **Commons last**, cheapest level-up first.
4. **Gold is never the blocker** (202,791 idle) — copies are. Never quote a hardcoded cost table;
   read the price off the card panel.
5. **Never touch** the 星光等級 `升級 5000` sink or the 寶石 (gem) row in `升級選項`.

Measured on this build:

| | 7→8 | 8→9 | 9→10 | 10→11 |
|---|---|---|---|---|
| rare (wildcards) | 50 | 100 | 200 | — |
| rare (gold) | 2,000 | 4,000 | 8,000 | — |
| common (wildcards) | 200 | 400 | 800 | 1,600 |
| common (gold) | 2,000 | 4,000 | 8,000 | 16,000 |

## Deck state — 2026-12-29 09:11 (after the third full pass)

| card | before | after | spent |
|---|---|---|---|
| Giant 巨人 | 8級 | **9級** | 100 rare + 4,000 gold |
| Mini P.E.K.K.A 迷你皮卡 | 8級 | **9級** | 100 rare + 4,000 gold |
| Fireball 火球 | 8級 | **9級** | 100 rare + 4,000 gold |
| Musketeer 火槍手 | 9級 | 9級 (0/200) | blocked — 200 rare needed, 85 left |
| Goblins 哥布林 | 9級 | 9級 (0/800) | blocked — 327 common left |
| Minions 亡靈 | 9級 | 9級 (0/800) | blocked |
| Archers 弓箭手 | 10級 | 10級 (6/1,000) | blocked |
| Spear Goblins 哥布林投矛手 | 10級 | 10級 (0/1,000) | blocked |

**Every deck card is now level 9–10.** Average 9.4. Elixir 3.4.

Stash after: **rare 85 · common 327** (from 385 / 327). Gold **202,791** · gems 915 · collection
level **184** · trophies 2,152.

**The next upgrade is not affordable today** — every remaining card needs 200+ rare or 800+ common.
The next lever is therefore **copies**, not gold: claim the pass and the Lucky Loop again after
crowns refill, and keep the block running.

## Executed passes (all verified by level badge + stat delta)

| pass | date | cards | gold | wildcards | blocks after |
|---|---|---|---|---|---|
| 1 | 2026-12-06 | Mini P.E.K.K.A 5→6, Fireball 3→5, Archers 3→4, Minions 4→5 | 74,649 → 73,899 | 2 rare | — |
| 2 | 2026-12-28 | Archers 9→10, Spear Goblins 8→9, Minions 7→8, Goblins 7→8, Fireball 6→7, Mini P.E.K.K.A 7→8 | 19,000 | common 3,080 / rare 631 | 17W–11L (60.7 %) |
| 3 | 2026-12-28/29 | Giant 7→8, Fireball 7→8, Musketeer 8→9, Goblins 8→9, Minions 8→9, Spear Goblins 9→10 | 20,000 | common 1,600 / rare 192 | 18W–12L (60.0 %) |
| 4 | 2026-12-29 | Giant 8→9, Mini P.E.K.K.A 8→9, Fireball 8→9 | 12,000 | rare 300 | running |

## Claims taken at the 2026-12-29 block boundary

| source | result |
|---|---|
| Royale Pass **幸運循環 20/20** | 骷髏飛龍 ×31 (318/2, 可以升級了！) |
| Shop **免費！** (card market) | **+800 gold** (205,991 → 206,791) |
| Pass free track, tiers 60–90 | no `領取` drawn — drained |
| Collection-level track | 190 / 200 rows 已領取; 210 not reached at level 184 |
| Events list | no `領取` rows (每日謎題 / 混沌試煉 only) |
| Trophy Road bubble | display-only milestone list, no `選擇` |

**The pass header read `已升級！` with no HK$ / price / `升級！` on screen**, so the premium lane was
open — but no green `領取` was drawn on any tier (60–90 all scrolled), so nothing there was claimable.
The only live claim was the Lucky Loop.

## Why no deck swap

Deck composition is unchanged: Goblins · Archers · Minions · Spear Goblins · Fireball · Giant ·
Mini P.E.K.K.A · Musketeer. The candidates (Battle Ram 9 / Valkyrie 6 / Knight 7) were rejected on
level grounds — they are lower than the cards they would replace, and this build has no evidence
that a different composition wins. Card levels are the measured lever; composition is not.

## Pitfalls re-measured on this pass

- **The bottom-nav row sits at y ≈ 1265 in this build, not 1286/1318.** Cards tab = **(320,1265)**,
  battle = (460,1265). Tapping (225,1286) four times did nothing because the shop page still had
  focus — the nav row had moved down past the coordinate in the skill.
- **The `升級選項` row height varies with panel content** (rare row at y 698–804, common row at
  y 779–790, gem row at 1007–1025). Always pick the `使用` button **nearest in y to the
  `稀有魔法外卡` / `普通魔法外卡` label**, never a fixed y — a wrong pick lands on the gem row.
- **Confirm the card NAME in the detail panel before converting.** The bottom row of `出戰牌組`
  does not keep a stable order between sessions: on this pass (124,812)=Fireball, (306,812)=Giant,
  (489,812)=Mini P.E.K.K.A — but a day earlier (136,859)=Fireball, (319,859)=Giant, (685,859)=Musketeer.
  Each upgrade was verified by the name in the panel AND the post-upgrade stat panel.
- **The per-card cap is the level's copy requirement**, not a fixed 20: Giant 8→9 showed
  `385/100` (stash 385, cap 100) and Mini P.E.K.K.A `285/100`.
- **`BACK` from the collection screen raises the exit-game dialog** (`確定要離開…` with 取消 at
  260,829). The way out is the **battle tab (460,1265)**, which returns to the lobby — confirmed
  this pass.
- **Gold totals on the collection screen lag a step.** After three 4,000 upgrades the top bar read
  202,791, i.e. only one upgrade's worth below the 206,791 start. Trust the cumulative delta from
  the lobby (206,791 → 202,791 = 4,000 shown late) and the per-card stat panels, not the
  collection screen's own gold field.
