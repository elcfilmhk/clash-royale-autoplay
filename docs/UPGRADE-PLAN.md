# Upgrade plan — real cards, real levels (2026-12-04)

Derived from `data/collection.json`, read off the live account. Card **identity** was resolved by matching the
in-game tiles against RoyaleAPI card art (`cr-api-assets/cards-150`) with ORB feature matching — 60–140 good
matches per card with a margin of 10–79 over the runner-up, and the same cards matched consistently on two
separate screenshots. **Levels** come from the collection badges, cross-checked against the card-detail popup
(騎士 2級, 弓箭手 2級, 亡靈 1級, 萬箭齊發 1級).

## 1. The library — 10 of 123 cards

| card | level | role |
|---|---|---|
| Knight 騎士 | **2** | mini-tank |
| Giant 巨人 | **3** | win condition |
| Musketeer 火槍手 | **3** | ranged DPS |
| Mini P.E.K.K.A 迷你皮卡 | **3** | tank killer |
| Goblin Hut 哥布林小屋 | **3** | spawner (spare) |
| Fireball 火球 | **3** | spell (spare) |
| Archers 弓箭手 | **1** | ranged support |
| Goblins 哥布林 | **1** | cycle |
| Minions 亡靈 | **1** | air |
| Arrows 萬箭齊發 | **1** | swarm clear |

**No card above level 3.** The earlier note in this repo claiming level 11–13 was an OCR artifact — Vision read
a badge `1級` as `11級` — and is withdrawn.

**The engine is naming the wrong cards.** `autoplay/cards.py` lists
`Knight · Firecracker · Minions · Arrows · Fireball · Giant · Mini-P.E.K.K.A · Valkyrie`.
**Firecracker and Valkyrie are not owned at all**, while Archers, Goblins, Musketeer and Goblin Hut are. Because
card identity is inferred from colour histograms against an old deck screenshot, a hand slot that is really
Archers can be labelled Firecracker — so the engine spends elixir believing it holds a card the account does not
have. That is a stronger explanation for "losses deal exactly 0 damage" than any strategy variant, and it should
be fixed before the next ladder series.

## 2. Deck change I'd make first — it costs no gold

| out | in | why |
|---|---|---|
| Arrows (lv 1) | **Fireball (lv 3)** | two levels higher in the same slot, and it kills Musketeer/Wizard-class troops, not only swarms |
| — | **Goblin Hut (lv 3)** | already level 3 and unplayed; a spawner behind the Giant extends every push |

Resulting 8: **Giant · Knight · Musketeer · Mini P.E.K.K.A · Archers · Goblins · Minions · Fireball** — six of
eight at level 3, none below 1.

## 3. Upgrade order (gold goes to the win condition first)

1. **Giant 3 → 4.** The only card that converts elixir into crowns. A level-3 Giant dies to any levelled
   defender; the extra HP is what makes a push reach the tower at all.
2. **Musketeer 3 → 4.** Behind the Giant it is the difference between "one troop dies" and "a push that trades".
3. **Mini P.E.K.K.A 3 → 4.** The deck's only real answer to their tank; at 3 it loses to a same-level PEKKA.
4. **Knight 2 → 4.** Cheapest meaningful jump (level 2 is the floor of the whole collection) and it is the card
   that must survive their counter-push.
5. **Fireball 3 → 4**, then **Archers / Minions / Goblins 1 → 3** — cheap, and they are the cycle.
6. **Do not** put gold into Goblin Hut past 3 unless the spawner plan is actually adopted.

## 4. In-game cadence

| cadence | action |
|---|---|
| every match | open chests, claim season/shop freebies, never leave a chest slot idle |
| every 7 h | request in this order: **Giant → Musketeer → Mini P.E.K.K.A → Knight** (requests cannot unlock new cards) |
| each arena | take the arena reward chest before pushing deeper — it is the only unlock path |
| weekly | `python tools/read_collection.py`, then re-check this table against the game |

## 5. Follow-up that is now cheap

The identity method works and needs no vision model and no manual labelling: ORB features against downloaded
card art. Wire it into `autoplay/cards_hist.py` as a calibration step so `DECK` in `autoplay/cards.py` matches the
8 cards actually in the deck, then re-run the paired leaderboard before spending more ladder matches — every
result recorded so far was produced by an engine that thought it was holding different cards.

---

## Pass `選擇獎勵` choices feed this plan (2026-12-06)

The Royale Pass choice tiers are now a first-class source of the thing that actually blocks the deck — **copies**.
Pick order (full rationale in `docs/PASS-CHOICE-PLAN.md`):

1. **稀有魔法外卡** — closes Mini P.E.K.K.A 9/10, Fireball 3/4, and feeds Musketeer/Giant
2. **普通魔法外卡** — closes Knight 13/50, Spear Goblins 4/20
3. rare deck card, in order **Mini P.E.K.K.A > Fireball > Musketeer > Giant**
4. common deck card, **Knight > Spear Goblins**
5. gold (only once a card is copy-complete — Archers and Minions already are)
6. chest, then currency, never cosmetics

Current deck state after this season's claims: gold **74,649**, gems **320**, level **56**,
Mini P.E.K.K.A **9/10**, Fireball **3/4**, Archers **12/10 (ready)**, Minions **36/20 (ready)**,
稀有魔法外卡 **×100 banked**. Four cards are one click from an upgrade; the only blocker left is the
commander-era UI hiding the card detail panel from automation.

---

## Executed 2026-12-06 — four upgrades, wildcard route found

The `收藏` / `牌組` card detail holds the wildcard control that finishes a short-of-copies upgrade: a small purple
card icon with a red badge at the **lower-left of the upgrade row, ≈ (285,1174)**. It opens `升級選項`
(`稀有魔法外卡 n/20` / 寶石, each with `使用` at ≈572,904), and confirming the `轉換魔法外卡` dialog at (400,876)
fills the missing copies.

| card | before | after | how |
|---|---|---|---|
| **Mini P.E.K.K.A** | 5級 9/10 | **6級** 0/20 | 1 rare wildcard + 4,000 gold |
| **Fireball** | 3級 3/4 | **5級** 0/10 | 1 rare wildcard + gold |
| **Archers** | 3級 24/10 | **4級** 14/20 | copies ready, 500 gold |
| **Minions** | 4級 39/20 | **5級** 19/50 | copies ready, 150 gold |

Gold 74,649 → **73,899** · gems 320 · collection level **59** · rare wildcards 100 → **98**.

Mini P.E.K.K.A is now the deck's highest-level troop (damage 472, HP 868) — the tank-killer that the whole
v7.20/v7.22 defensive rework was built around is finally levelled above the opponents it was losing to.

**Rule learned the hard way:** a visible `升級` button is not evidence an upgrade is possible; only a changed level
badge is.

### Second pass (same session) — plan executed to its limit

Followed the priority ladder into `收藏`/`牌組` and used the wildcard control on every rare card that was short:

| card | before | after | notes |
|---|---|---|---|
| **Musketeer** | 5級 6/10 | **6級** 0/20 | dialog auto-sized to 4 wildcards |
| **Giant** | 3級 2/2? / 4級 | **4級** 3/4 | wildcards, then 3/4 short of level 5 |
| **Mini P.E.K.K.A** | 5級 9/10 | **6級** 0/20 | done in the first pass |
| **Fireball** | 3級 3/4 | **5級** 0/10 | first pass |
| **Archers** | 3級 24/10 | **4級** 14/20 | copies ready |
| **Minions** | 4級 39/20 | **5級** 19/50 | copies ready |

**Hard limit found:** the `n/20` beside `稀有魔法外卡` is a **per-card cap**, not the stash size. A card that reads
`0/20` cannot take another wildcard — `使用` silently does nothing. That is why Giant stops at 3/4 while ~90 rare
wildcards still show in the account.

`升級選項` also offers **卡等提升藥水** (temporary level boost — expires, so not taken) and **魔法碎片**.

End state: gold **73,449** · gems **320** · collection level **59** · deck levels
Knight 5 · Archers 4 · Minions 5 · Spear Goblins 4 · Fireball 5 · Giant 4 · Mini P.E.K.K.A 6 · Musketeer 6.
