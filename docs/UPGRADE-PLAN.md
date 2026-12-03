# Upgrade plan — what to level, in what order, and why

Written 2026-12-04 against the live account (`data/collection.json`). **Read the correction first — the deck the
bot thinks it plays is not the deck the account owns.**

## 1. What the account actually has

- **10 of 123 cards owned** (`已收集：10/123`).
- Cards confirmed by name from the detail popup (Traditional Chinese UI):
  騎士 **Knight**, 弓箭手 **Archers**, 亡靈 **Minions**, 萬箭齊發 **Arrows**, 火槍手 **Musketeer**,
  哥布林小屋 **Goblin Hut**, 哥布林牢籠 **Goblin Cage**, 骷髏兵 **Skeletons**, 炸彈兵 **Bomber**,
  雷電法術 **Lightning**.
- Levels read so far: **Knight 2, Archers 2, Minions 1, Arrows 1**; the rest of the deck shows badges at
  levels 1 and 3. **Nothing above level 3** — an earlier note in this repo claiming level 11–13 was an OCR
  artifact (Vision read `11級` off a `1級` badge) and has been withdrawn.

**Correction that matters more than any upgrade:** the engine assumes
`Knight · Firecracker · Minions · Arrows · Fireball · Giant · Mini-P.E.K.K.A · Valkyrie`. Of those, only Knight,
Minions and Arrows are confirmed owned — **Firecracker, Fireball, Giant, Mini-P.E.K.K.A and Valkyrie are not in
the 10-card library.** The real deck looks like a Knight/Archers/Musketeer/Goblin-Hut cycle, not a Giant cycle.
Until `autoplay/cards.py` is corrected, the histogram identity mapping names cards that aren't in hand, so every
cost and every decision in the engine is computed for the wrong card — that is very likely the real reason losses
deal exactly 0 tower damage.

## 2. Upgrade order (once the deck is confirmed)

Rule used: **win condition → the card that keeps the win condition alive → the spell → the cycle**, and within a
tier the cheapest upgrade first. At levels 1–3 every step is cheap; the binding constraint is *copies*, not gold.

1. **Knight (lv 2 → 4 first).** It is the deck's only real tank and the only card confirmed at level 2. A level-2
   Knight dies to any levelled push, which matches the pattern where the enemy walks through and takes three
   crowns in 35 s.
2. **Musketeer (lv ? → 4).** Long-range DPS behind the Knight; it is the card that turns a defensive stand into a
   counter-push. Confirmed owned, level not yet read.
3. **Archers (lv 2 → 4)** and **Minions (lv 1 → 3)** next: cheap, Common-equivalent, and they cover air — the deck
   currently has no reliable answer to air.
4. **Arrows (lv 1 → 3).** The only spell confirmed owned; it clears swarms so the Knight survives.
5. **Goblin Hut / Goblin Cage / Skeletons / Bomber** only as filler until a real win condition is unlocked —
   do not spend gold past level 3 on them.
6. **Unlock before upgrading:** the library lacks a win condition. Witch, Bowler, Snowball, Graveyard (the
   earlier 4-unlock target) remain the goal, but **Giant** is the cheaper first step and the deck was designed
   around it. Unlocks come from chests/arena rewards only — the 7-hour request cycle cannot unlock cards.

## 3. What to do in-game, in order

| cadence | action |
|---|---|
| every match | open chests, claim season rewards and shop freebies (never leave a chest slot idle) |
| every 7 h | request the highest-tier owned card that is in the deck: **Knight** (Common) → **Archers** → **Minions** |
| each arena | take the arena reward chest before pushing deeper; arena rewards are the unlock path |
| weekly | re-run `python tools/read_collection.py` + `python tools/collection_plan.py` and compare levels |

## 4. Blocking step before any strategy work

Read the remaining deck-card names (3 of 8 slots) and their levels, then correct `DECK` in `autoplay/cards.py`.
The read method that works on this build:

1. Dismiss `皇室分紅` with **關閉** (otherwise the bottom tabs ignore taps).
2. Cards tab at `(240,1290)` → `牌組` / `收藏` / `我的牌庫` text tabs.
3. Tap a card tile (≈70 px above its level badge) → the popup shows the Chinese name and the level, plus
   `升級` / `移除` buttons.
4. Leave with the popup's close area, **not** the hardware back button — back raises
   `確定要離開《部落衝突：皇室戰爭》？` and the next tap lands on that dialog instead of a card.

Script: `tools/read_deck.py` — it works when the popup actually opens (Knight and Archers were read this way),
but the popup read is unreliable across slots: taps frequently land on the grid instead of a card, so 4 of 8
slots came back unread. Popup screenshots are kept in `shots/dkpop.jpg` so a failure can be re-read offline
rather than re-tapped. The dependable path is a screenshot of the 牌組 screen with the cards visible.
