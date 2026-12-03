# CARD PLAN — what to collect, what to request, what to upgrade

Purpose: get the account from "8 starter cards" to "can field a current meta deck" without guessing.
Generated and checkable with `python tools/collection_plan.py` (meta list: 358 Nov-2026 decks from
RoyaleFish's `league_decks_web.json`; collection: `data/collection.json`).

## 1. Where the account is

Owned (from the deck the bot plays): **Knight, Firecracker, Minions, Arrows, Fireball, Giant, MiniPekka,
Valkyrie**. A battle hand also showed **Musketeer**, so the collection is probably larger than 8 — update
`data/collection.json` from the Collection screen (level + copies) and re-run the planner.

Meta decks: **358** loaded. The closest deck to this collection is **4 cards away**:

> Giant · MiniPekka · Minions · Arrows · **Witch · Bowler · Snowball · Graveyard**

That is a Giant + Graveyard control deck, and it reuses half of what we already own. It is the cheapest
real upgrade path we have: four unlocks, no rework of the current deck.

## 2. Mechanics that constrain the plan (Supercell / current guides, Nov 2026)

| Constraint | Value | Consequence for us |
|---|---|---|
| Card requests | **every 7 h**, Common and Rare only | at most ~3-4 requests/day; most of the deck fills slowly |
| Requests unlock new cards? | **No** — "you cannot receive new cards through requests" | unlocking Witch/Bowler/Snowball/Graveyard must come from chests, shop, season rewards |
| Max card level | **16** (since 2025-11-24) | the last steps dominate the cost |
| Gold to max | Common 365,625 · Rare 365,600 · Epic 364,400 · Legendary 355,000 · Champion 335,000 | rarity barely changes gold; **copies** do (23,086 common vs 596 epic) |
| Last step 15→16 | 120,000 gold, every rarity | the last two levels are ~57% of a common card's total gold |
| Whole 8-card deck to 16 | ≈ 2.9 M gold | this is a months-long target, not a week |
| Season boosts | a few cards play at King Tower level all season | check the current boost before spending gold |

## 3. Order of work

**Phase 1 — unlock the four missing cards (no gold needed).**
Witch, Bowler, Snowball, Graveyard. Sources: chests (open every slot on cooldown), shop/specials, season
rewards. Requests cannot do this. The bot's between-match navigation should collect chests and claim
rewards so slots never sit idle — that is the "collect while we play" rule.

**Phase 2 — request the cheap enablers (7 h windows).**
The planner ranks cards by how many of the nearest meta decks they unlock, restricted to requestable
(Common/Rare) cards:
`BarbLog` (23.2) · `Zap` (18.6) · `Log` (14.2, if owned as a legendary it can't be requested) ·
`ElectroWizard` (10.6) · `Assassin` (10.2) · `Ghost` (10.2) · `Tornado` (9.6) · `BattleRam` (9.6) ·
`Bowler` (9.0) — Bowler is both a target-deck card and requestable, so it should be first among equals.

**Phase 3 — upgrade in this order, once the deck exists:**
1. **Win condition** (Giant, then Graveyard) — its level decides whether a push reaches the tower.
2. **Spells** (Arrows, Snowball) — damage scales with level and they carry across decks.
3. **Shared supports** (MiniPekka, Minions, Bowler, Witch) — keep all eight within one level of each other;
   eight cards at the same level beat four maxed ones.

**Phase 4 — keep the list fresh.** `python tools/collection_plan.py --refresh` re-downloads the meta list;
re-run after any collection change so the "closest deck" stays honest.

## 4. Automation hooks (not yet implemented)

- **Chest/reward collection**: after each match, tap through chest slots, season rewards and shop freebies
  before queuing again. Cheap to add to `autoplay/runner.py` (`run_series` already dismisses popups).
- **Request cards**: needs the clan screen; every 7 h, request the top requestable card from Phase 2.
- **Collection OCR**: read the Collection screen once per session into `data/collection.json` so the plan
  is measured rather than assumed.

## 5. Honest limits

- The meta list is **Nov 2026**; by the time the four unlocks happen it may have drifted. Re-run `--refresh`.
- Card levels in `collection.json` are `null` until we read them from the game, so the gold estimate is a
  floor, not a forecast.
- The planner optimises "fewest unlocks to a meta deck", not "strongest deck for our skill". A deck we can
  actually pilot (see the simulator results: simple cycle policies beat elaborate ones) may beat a
  technically-meta deck we play badly.


## Reading levels off the game (status 2026-12-04)

| step | tool | state |
|---|---|---|
| levels + copy counts | `tools/read_collection.py` (Apple Vision OCR) | **works** — 6/6 cards on the deck view, `1級` / `25/4` tokens parsed |
| card identity | `tools/label_cards.py` (numbered contact sheet → `data/card_labels.json`) | built, needs one pass over real crops |
| writing `data/collection.json` | `read_collection.py --write` | wired, waiting on identity |

**Blocker:** driving the game UI to the full Collection grid from a script is unreliable on this build — two
attempts started unintended ladder matches (both played out and are in `runs/results.jsonl`), and the collection
sub-views (tower troops, "unlock at arena N") are easy to land in by accident. The safe path is a human-opened
Collection screen or a screenshot: drop a capture in `shots/`, run `read_collection.py --image <path>`, then one
labelling pass.

Numbers we do have: the deck screen shows per-card levels, and the deck itself is Knight 3 · Firecracker 3 ·
Minions 3 · Arrows 3 · Fireball 4 · Giant 5 · Mini P.E.K.K.A 4 · Valkyrie 4.


## What the account actually owns (read live 2026-12-04)

Correction to an earlier reading in this session: the grid badges OCR as `1級`/`3級`, but the **card detail
popup says `11級` / `13級`** — Vision drops the leading `1` on the badge. The account's cards are **level 11-13**,
not level 1-3, and the earlier "all level 1-3" note was an OCR artifact, not a finding.

- **Cards collected: 10 of 123** (`已收集：10/123` in 我的牌庫 / card library).
- Names read from the detail popups (Traditional Chinese, as the game is set): 弓箭手 (Archers), 萬箭齊發
  (Arrows), 哥布林小屋 (Goblin Hut), 哥布林牢籠 (Goblin Cage), 骷髏兵 (Skeletons), 炸彈兵 (Bomber),
  雷電法術 (Lightning, 史詩/Epic, 11級).
- **Open question that matters:** that list does not match the deck the bot assumes it is playing
  (Knight · Firecracker · Minions · Arrows · Fireball · Giant · Mini-P.E.K.K.A · Valkyrie). Only Arrows is
  common to both, and the library holds 10 cards while the assumed deck needs 8 specific ones. If the deck is
  different, the histogram card-identity mapping in `autoplay/cards_hist.py` is naming the wrong cards, and every
  cost/decision in the engine is based on the wrong card — worth resolving before any further strategy work.

How to read a card reliably: tap the card tile in 牌庫 → the popup shows the name and level → `adb` back returns
to the grid. Done by script in this session; positions are (124/308/491/672, y-70 above each badge).

Navigation notes for next time: the 皇室分紅 modal must be dismissed with 關閉 before the bottom tabs respond;
the cards tab is at (240,1290); 牌組 / 收藏 / 我牌庫 are text tabs inside. Back-presses on the library can raise
a "確定要離開《部落衝突：皇室戰爭》？" dialog — cancel it with 取消.
