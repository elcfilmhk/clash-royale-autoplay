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

---

## 8. The verified runbook (the order that actually works)

### Claim

1. **Collection level:** `領取` at (157,38) → `領取` on the milestone row (580,430) → chest → `確定` (400,1274).
2. **Royale Pass:** dismiss the `該選單包含…` hint bubble first (tap 400,950) — it covers the banner and eats the
   tap — then tap `皇室通行券`.
3. **Tap the small `領取` at x ≈ 141 on the LEFT of each tier.** Never the centre `領取獎勵` (paid chooser), never
   x ≥ 500 (paid column).
4. **Each `領取` is a chest SEQUENCE:** tap the chest body repeatedly — (410,560), (410,700), (330,620),
   (490,620) — one reward per tap. One claim produced **eleven** rewards.
5. `你已完成獎勵之路` ends the *track* only; **幸運循環** still owes daily `魔法幸運寶箱` (all elapsed days unlock
   at once). Claim those before spending a choice tier.
6. **`選擇獎勵`:** 4 options on the first choice tier, 2 afterwards. Priority in `docs/PASS-CHOICE-PLAN.md`.

### Upgrade

1. Cards tab (225,1286) → **`牌組` (240,146)** — **not** `組建`, which is the commander view.
2. Deck 4×2 grid: x ≈ 123/307/489/672, rows y ≈ 510 / 807; copies counter ~47 px below the card.
3. Card → `資訊` → detail with `升級` + gold cost.
4. **Short of copies:** tap the **wildcard icon at ≈(285,1174)** — small purple card with a red badge, lower-left of
   the upgrade row → `升級選項` → `使用` (≈572,904) → confirm `轉換魔法外卡` (400,876) → copies fill.
5. Dismiss the reveal → `升級` (460,1132) → `確認` (459,978).
6. Verify by the **level badge and stat deltas**. A visible `升級` button is **not** evidence an upgrade is possible.

### Navigation lesson

When a screen refuses to open, **change the scroll position before re-mapping coordinates**. Jerry's hint — scroll
the pass until the `39` badge with the upward arrow is out of view — landed directly on the deck screen that
`組建` never reached.

### 9. The pass badge is a crown counter, not a claim tally

Settled 2026-12-06 after six full scroll sweeps of the track returned **zero** `領取` buttons while the lobby still
showed `皇室通行券` + **39**:

- That number is the **crown count / tier index**, not "39 rewards unclaimed". It does not reach zero by claiming.
- The **`17/20`** under it is **Lucky Loop progress** — 17 of the 20 crowns needed for the next `魔法幸運寶箱`.
- With `你已完成獎勵之路` on screen and no `領取` anywhere on the track, the only remaining path is:
  **win battles → earn crowns → reach 20/20 → claim that chest**.
- Claimed during this sweep anyway: collection-level 62 reward (`炸彈兵 ×20`, plus `20x 普通魔法外卡` auto-converted
  because the magic-item inventory was full).

Resources after: gold **73,449** · gems **320** · collection level **62** · pass crowns **39** · Lucky Loop **17/20**.

### 10. 歡迎特惠包 (Welcome Pack) — 10-day grid, tap the ICON

Entry: lobby `領取` at ≈(206,647), and the free-side chest on the pass. Header `歡迎特惠包` + `離結束還有：10天…`.

- **Tap the reward icon, not the green `領取` label.** The label does nothing; the icon claims.
  Gold bag ≈(204,270), chests ≈(425,265) and ≈(647,265), 1000-gold ≈(180,555).
- Chests then show `點擊打開` — keep tapping to open them.
- **Claimed:** 500 gold + 1000 gold + 2 chests → **加農炮 (Cannon) `已解鎖！` ×200**.
  Gold 73,449 → **74,949**, collection level 62 → **63**.
- The grid **shifts left after each claim** — re-read positions between taps.
- Remaining cells are time-locked (`7小時59分鐘`, `1天7小時`, `2天`, `3天`, `4天`): they become claimable on their timers.

### 11. Walking the pass track tier by tier (1 → 90)

**Scroll gesture (the only one that works):** `input swipe 287 644 287 950 1100` — a slow ~1100 ms drag started on
the gold diamond tier badge. **Down = lower tier, up = higher.** Fast swipes and horizontal flicks do nothing.

**Lanes:** free = small `領取` at **x < 300**; premium = `領取獎勵` / `選擇獎勵`, identified by **padlocks on the
chooser's title bar** (the tiles themselves look normal). Verified at tiers 90, 61, 59 and 36 — a header-padlocked
chooser is **never selectable** on a free account.

**Tier caveat:** the left `領取` **works at ≈1–55** and is **inert at ≈56–90** (never clears, gold unchanged,
tapping loops). Count a claim only on a gold/gem/level/copies delta.

**Reward resolution:** chest → tap the body repeatedly (410,560) (410,680) (330,620) (490,620) (410,640) →
`確定` (400,1274). Blank frames are the animation.

**Traps:**
- a `領取` tap can land on the lobby **trophy panel** (`X25 / 750 / 1000 / 700 / 660 / 625`) — confirm `皇室通行券`
  is still on screen before reading a tier
- opening the chooser ticks the *tier* down (38 → 37) while the **lobby crown badge stays 38** — only the badge and
  resource deltas are progress
- `你已完成獎勵之路` does **not** mean the badge will reach zero: it is the crown count feeding the `17/20`
  Lucky Loop bar, which only battles move

### 12. Walk result — 2026-12-06 (1 → 90 attempt)

| | value |
|---|---|
| Gold | 74,949 → **76,444** (+1,495 across the walks) |
| Gems | 320 |
| Collection level | 63 |
| Pass crown badge | 38 → **33** (5 tiers claimed) |
| Season progress | 17/20 |
| Crown chest | refreshes in 5h28m |
| Trophies / clan | 660 · 無部落 |

Credited claims happened at **tiers 13, 15, 40, 38** — all in the low band, consistent with the rule that the left
`領取` is alive below ~55 and inert above ~56.

**Known automation gap:** a `領取` tap near the bottom of the track can land on the lobby **trophy panel**
(`X25 / 750 / 1000 / 700 / 660 / 625` + `獎盃數達到…`). The recovery that works is one tap on `確定` (400,1290),
then `400,950` to clear the hint bubble, then `578,221` to reopen the pass — in that order. Recovery loops that
skip the `確定` step stall indefinitely.

### 13. CORRECTION — the crown badge is a claim counter, and it pays

An earlier entry in this file claimed the left `領取` is "inert above tier ~56". **That was wrong.** Verified later
the same day at **tier 85**: tapping the left `領取` took the badge **33 → 32** and credited **+1,600 gold**
(76,444 → 78,044).

**The correct model:**

- **1 crown = 1 tier claim.** The badge is the number of claims still available, not leftover currency.
- Claims pay at every tier tested (13, 15, 38, 40, 85) — gold and cards, sometimes via a chest sequence.
- The `傳奇魔法外卡` / `獲取通行券！` banner that appears mid-sequence is the **premium preview** for that tier, not a
  paywall on the claim — the free reward is still credited.
- Earlier "inert" readings were failed resolutions: the chest sequence never completed, so no delta appeared. The
  fix is to keep tapping the chest body until the pass screen returns, then read gold.

**Consequence:** a badge of 33 means **33 claims left to collect**. Working the track tier by tier is the whole job.

### 14. Badge grind, verified numbers (2026-12-06 late)

Running the "tap the left `領取`, resolve the chest, re-read the layout" loop in batches:

| milestone | badge | gold | gems |
|---|---|---|---|
| start | 30 | 78,576 | 320 |
| after 4 claims | 27 | 79,378 | 320 |
| after 9 more | 21 | 80,217 | 330 |
| after 12 more | **18** | **80,791** | 330 |

So **12 claims → +2,215 gold and +10 gems**, i.e. ~185 gold per claim on average (tier 85 was an outlier at 1,600).
**1 crown = 1 claim, confirmed at scale.**

**Automation notes:**
- the layout re-flows after every claim, so coordinates must be re-read each time — never reuse a stored position
- the loop reliably nets 2–6 claims per pass before drifting onto the lobby **trophy panel**; recovery is
  `確定` (401,1289) → hint-bubble tap (400,950) → `578,221` to reopen
- never blind-tap `400,1290` while the game may be backgrounded — on one run it launched Zoom instead

### 15. SAFETY — the grind can drift onto the HK$88 purchase offer

One batch ended on `全《皇室戰爭》最划算！…解鎖90多項獎勵！…HK$88.00 …確定` — the premium-pass purchase offer. It sits
on the same screen as the reward rows (`升級！` at ≈573,331), so a stray tap near the upgrade banner reaches it.

**Recovery: press BACK, never `確定`.** Verified afterwards: no purchase sheet appeared and balances were unchanged
(gold 80,791 · gems 330), so nothing was bought.

**Rules added:** never tap within ~100 px of `升級！`; never blind-tap `(400,1290)` while the game may be backgrounded
(one run launched Zoom); confirm `皇室通行券` is on screen before any coordinate tap.

### 16. Track exhausted — 2026-12-06 end of run

Full sweep: **32 consecutive drags** from tier 90 to the bottom of the track returned **zero `領取` buttons** at any
tier, with the pass badge pinned at **12**.

Session totals from the badge work:

| | start | end |
|---|---|---|
| Pass crown badge | 38 | **12** |
| Gold | 74,949 | **82,325** (+7,376) |
| Gems | 320 | **330** |
| Collection level | 62 | 63 |

**Conclusion:** every claimable tier on the free track has been taken (26 claims). The remaining 12 crowns are
residue that no longer maps to a claimable tier — they feed the `17/20` Lucky Loop bar, which only battles move.
**A non-zero badge is not evidence of unclaimed rewards.** Further sweeps are wasted effort; the only path to more
Lucky Loop chests is winning matches.

**Purchase-offer note:** the guarded loop made contact with the HK$88 offer **5 times** across all runs and backed out
every time with BACK — **zero purchases**, balances verified unchanged after each.
