# Rewards map — where the free stuff actually is

Measured on device `R83W90N98RB` (SM-X115), screen **800×1340**, accounts state:
trophies 660 (Arena 3), collection level 49, gold 63,704, gems 285, no clan.

This file exists because a year of automated runs reported **"nothing to claim"** while a claimable
Royale Pass tier sat in plain sight. The cause was a wrong button, not a missing reward. Every rule
below is written from a failed attempt, so treat deviations as bugs, not as style.

---

## 1. Royale Pass — free column (the one that was missed)

```
[ tier 73 ]  領取獎勵(centre, PAID)        750 (paid)
     領取 (x≈141, FREE)   ← this one
```

| element | position | truth |
|---|---|---|
| pass entry | `皇室通行券` text, top-right of arena | locate by **text**; the coordinate moves between seasons |
| **free claim** | small `領取`, **x ≈ 141**, one per tier | **this is the real free reward** |
| paid chooser | big `領取獎勵`, centre (x ≈ 236) | opens `選擇獎勵` → every option replies `透過皇室通行券解鎖！` / `獲取通行券！` |
| paid column | x ≥ 540, includes `升級！` | never tap |
| progress | crown badge at the top of the pass | falls when tiers are claimed (observed **90 → 84**) |

**Claim flow:** tap left `領取` → chest appears (`點擊打開`) → tap chest → card/currency panel →
`確定` at (400,1274) → next tier. Repeat, scrolling the track down to expose more tiers.

**Verified in one pass:** +717 gold, +971 gold, +15 gems, Spear Goblins cards,
**稀有魔法外卡 ×100** (Rare Magic Wildcard ×100 — converts to any rare card), collection level **48 → 49**.
Gold 62,016 → 63,704 · gems 270 → 285 · crown badge 90 → 84.

**Payment trap:** `(579,222)` has opened the pass and has also opened a **Google Play cash-payment sheet**.
Read the screen after every tap; on `Google Play` / `付款` / `購買` press BACK immediately and verify gold and
gems are unchanged before doing anything else.

---

## 2. Trophy panel — the red `2` is not a reward count

| element | position | truth |
|---|---|---|
| trophy panel | right of `對戰`, **(660,1035)** | opens `遊戲模式` (Game Modes) |
| `榮耀之路` card | left card in that menu | Trophy Road reward track — **card would not open** from taps at its label or centre; treat as unverified |
| `合成奇兵` | middle card, `倒數計時：24天1小時`, `新！` | the new merge mode — one of the 2 alerts |
| `競技模式 → 天梯` | bottom, `獎盃數達到13000即可解鎖` | locked at 13,000 trophies |

The **red `2`** counted two `新！` flags: the new merge mode (*"歡迎來到合成奇兵！"*) and a commander unlock
(*"新統帥已解鎖！皇室國王"*). Opening each consumed the badge and **granted nothing**. Never report a badge
as a pending reward.

---

## 3. Collection Level track

- Entry: top-left `領取` badge at **(157,38)**.
- Milestones every 10 levels; `領取` sits to the right of a milestone row.
- State at time of writing: **48** with `已領取` on 40 and 50; next reward at **60**.
- The claim that took level 48 → 49 came from the pass, not from this track.

## 4. Shop — card market

- Entry: shop tab **(90,1286)**, needs a **double tap** (the first only wakes the tab bar).
- Three rotating card packs. The free one shows **`免費！`**.
- Taken this cycle: `迷你皮卡 X4 已收集！`, `萬箭齊發 X2 已購買！`, `哥布林 X10 已購買！`.
- Refresh timer observed: **11h43m** — nothing to do until it rolls.
- Rows scroll **horizontally**; the page scrolls vertically.

## 5. Chests and time gates

| gate | observed | action |
|---|---|---|
| crown chest | `皇冠 離刷新還有 11h44m` | wait |
| chest 2 | `1天4小時` | wait |
| 魔法幸運寶箱 | `達到4階競技場可升級` | needs Arena 4 |
| shop refresh | `11h43m` | wait |
| pass season | `1天4小時` left | crowns expire with the season — spend them |
| 合成奇兵 mode | `24天1小時` left | new mode, not a reward |

---

## What actually gates deck progress

Copies, not gold. Deck state: Knight 5 · Archers 3 · Minions 3 · Spear Goblins 4 · Fireball 4 · Giant 5 ·
Mini P.E.K.K.A **5 (9/10 copies)** · Musketeer 5. Gold 63,704 is idle because every card reports
`needs copies`.

The **Rare Wildcard ×100** claimed from the pass removes that blocker for rare cards. Spending path:
Cards tab → the card → `升級` → `確認`. Wildcards convert on the upgrade prompt.

## Automation

`tools/claim_rewards.py` — OCR-driven, no hardcoded click points for rewards.

- `--explore` surveys without claiming.
- `--pass` also drains the Royale Pass free column (`drain_pass()`).
- Refuses to act unless the lobby is confirmed, so a run colliding with a match is a no-op.
- Aborts on any purchase screen.
- **Never taps (401,1318)** — that is the `對戰` battle button and can start a match.

Scheduled: cron `72d5e86094c0`, 09:00 and 21:00 HKT, local delivery.

## Reporting rule

Three signals, strongest first: **resource delta** on the top bar → **crown badge drop** → a completed-state
string (`已領取` / `已獲得` / `已解鎖！` / `已購買！`). `獲得` alone is not evidence — it appears inside
`升級後還可獲得 10`. A run that cannot show one of the three must say `nothing new`.

---

## 6. Trophy Road — official mechanics vs what this build exposes

Read from Supercell support (`support.clashroyale.com` 榮耀之路 / 賽季榮耀之路 / 皇室通行券) on 2026-12-06:

- **Rewards paid:** cards, **Wild Cards**, chests, gold, gems, emotes (Celebrating Knight @2,200 trophies,
  Clapping Royal Ghost @4,000), trade tokens.
- **Permanent and non-expiring.** One claim per milestone; milestones sit between arenas as well as at them.
- **Arena gates** at 4,000 / 5,000 / 6,000 trophies protect against dropping below the gate. Crossing **4,000**
  is the biggest single jump available from 660 (10,000 gold + 500 gems reported at that gate).
- **Seasonal Trophy Road** unlocks at **14,000 trophies** + a completed normal road — not reachable at 660.
- Supercell names the entry as "點擊遊戲主介面的競技場圖示".

**What this build actually does (measured):**

| attempt | result |
|---|---|
| trophy panel right of 對戰 **(660,1035)** | opens `遊戲模式`; its `榮耀之路` card (150,475) only dismisses the menu |
| `對戰獲勝獎勵` banner **(401,427)** | opens the **crown-chest preview** — `寶箱內容`, `200%`, `更高等級，更多獎勵！`, refresh ~9h44m |
| pass bottom `領取` **(567,885)** | **opened a mystery-chest reward screen** (3 stars, purple `?` chest, three gold `?` coins) |

The third one matters: Supercell documents that unclaimed pass rewards surface as a **`領取` button at the bottom
of the pass screen** when a season ends. That button is a legitimate catch-up claim — not the paid column.

**Current blocker:** that chest screen did not respond to taps, swipes, a long press, or a force-stop + relaunch
(the game then showed `失去連線 請重新登入` and restored to the same chest). **Nothing was credited**; balances
stayed at gold 63,704 / gems 285. Recorded as stuck, not as claimed.

### 7. The pass bottom `領取` works — it is a chest sequence, not a single reward

Correcting the earlier "stuck" note: the mystery-chest screen **does** open, it just needs repeated taps **on the
chest body** (y ≈ 500–760, x ≈ 300–520), and each chest hands over one reward before the next appears. The
sequence from one pass-bottom `領取`:

| # | reward |
|---|---|
| 1 | 金幣 ×100 |
| 2 | 亡靈 (Minions) ×36 → `可以升級了！` |
| 3 | 金幣 ×400 |
| 4 | 火球 (Fireball) 3/4 |
| 5 | 火槍手 (Musketeer) 5/10 |
| 6 | 骷髏墓碑 ×2, 120/2, `可以升級了！` |
| 7 | 骷髏兵 (Skeletons) 162/2 |
| 8 | 騎士 (Knight) 13/50 |
| 9 | 弓箭手 (Archers) 12/10, `可以升級了！` |
| 10 | 哥布林牢籠 (Goblin Cage) 10/2, `可以升級了！` |
| 11 | 金幣 ×400 |

**Totals verified:** gold **63,704 → 67,704 (+4,000)**, pass crown badge **84 → 67**, collection level **49 → 53**,
cards owned 15 → 16 (瓦基麗武神 Valkyrie **已解鎖！** from the collection-level `領取` at (156,39) → (580,430)).

The collection-level badge works the same way: `領取` on the milestone row → chest → repeated chest taps.
