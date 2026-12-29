# TEAM-3000 — deck and card-level path to 3000 trophies

**Date:** 2026-12-29 · **Account state (live):** 2317 trophies, gold 241,146, gems 915,
collection level 219 · **Deck avg elixir 3.4**

Arena band: 2300–2599 = Arena 8 (Frozen Peak); 2600–2999 = Arena 9 (Jungle Arena);
3000 = Arena 10 gate. Target gap = **683 net trophies**.

Equipped deck (出戰牌組, read live):

| # | Card | Rarity | Lvl | Copies |
|---|---|---|---|---|
| 1 | Goblins 哥布林 | common | 9 | 0/800 |
| 2 | Archers 弓箭手 | common | 10 | 206/1000 |
| 3 | Minions 亡靈 | common | 9 | 0/800 |
| 4 | Spear Goblins 哥布林投矛手 | common | 10 | 0/1000 |
| 5 | Fireball 火球 | rare | 9 | 0/200 |
| 6 | Giant 巨人 | rare | 9 | 0/200 |
| 7 | Mini P.E.K.K.A 迷你皮卡 | rare | 9 | 0/200 |
| 8 | Musketeer 火槍手 | rare | 9 | 0/200 |

Deck average level = **9.25** (six 9級, two 10級). `data/collection.json` is dated 2026-12-19 and
`docs/UPGRADE-PLAN.md` 2026-12-04; both are stale — the live table above is the source of truth.

---

## 0. Bottom line

1. **Keep the 8-card deck. Make no swap.** It is the only deck whose eight cards are all 9–10級;
   every off-deck "upgrade-ready" card is level 1 (common) or 3 (rare) and tops out at 8–9級 with its
   current copies.
2. **No deck upgrade is buyable today.** Archers 10 → 11 shows **206/1000** after the ×200 claim
   (the `↑` on the tile is an upgrade-arrow marker, not a leading digit; verified live at 15:00 —
   the card panel shows 升級 15,000 but the copies are still 794 short). Gold is not the constraint.
3. **Hold the wildcards.** 95 rare < 200 and 347 common < 800: neither pool closes any card, so they
   change nothing today.
4. **Join a clan.** The account is `無部落`, so the 7-hour request lever is currently worth zero.
   With a clan, request **rares first** (12 rare copies/day): rare copies are the long pole (~59 days
   for the 705 rare shortfall vs ~10 days for the 1,253 common shortfall).
5. **Trophy maths:** the two 30-match blocks at 9–10級 were ~60%. At 60% and ±30 per result, 3000 is
   **~114 matches** away; at 55% it is ~228. Below 50% the account stalls. The level floor for the
   2600–3000 stretch is all eight at 10級 or better — 2,400 copies / 63,000 gold (1,958 copies after
   wildcards).

---

## (a) Is this the right Arena 8 deck? — no swap

**Meta check (files, not opinion).**

- `data/meta_decks.json` — 358 meta decks. Overlap with this deck: **0 decks share ≥4 of 8**;
  8 decks share 3, 51 share 2, 113 share 1, **186 share 0**. The deck is not a meta list.
- `docs/DECK-META-WINRATES.md` — 156,160 ranked replay battles: our exact deck has **0 battles**;
  no deck in the sample shares ≥5 of our 8; **every** winning deck (≥60 battles) runs evolutions
  and/or heroes, and the account owns none. Cards we own sit at the 53.3% baseline (Giant 53.8%,
  Mini P.E.K.K.A 53.5%, Fireball 54.0%).
- The same file's conclusion is the operative one: *deck selection among owned cards is not the
  win-rate lever; card levels and evolutions are.* A swap cannot buy levels.

**Off-deck cards that are copy-ready — and why none can replace a 9–10級 card.**
The `/2` counter means the next rung needs 2 copies, i.e. these are level 1 (common) or level 3
(rare). Using the standard copy ladder (common 1→9 = 786 copies; rare 3→9 = 186 copies):

| Card | Rarity | Copies | Highest reached | Short of 9 | Gold to that level |
|---|---|---|---|---|---|
| Mortar 迫擊炮 | common | 494/2 | 8級 | 292 to 9 | 3,625 |
| Royal Recruits 皇家衛隊 | common | 1050/2 | 9級 | 536 to 10 | 7,625 |
| Hog Rider 野豬騎士 | rare | 110/2 | 8級 | 76 to 9 | 3,600 |
| Three Musketeers 三個火槍手 | rare | 60/2 | 7級 | 26 to 8 | 1,600 |
| P.E.K.K.A 皮卡超人 | rare | 6/2 | 5級 | 10 to 6 | 200 |
| Guards 骷髏守衛 | rare | 5/2 | 4級 | 1 to 5 | 50 |
| Skeleton Army 骷髏軍團 | rare | 3/2 | 4級 | 3 to 5 | 50 |

Even the best (Royal Recruits, 9級) only matches the weakest deck cards and brings no archetype
fit. A swap would replace a 9–10級 card with ≤9級 — a guaranteed level downgrade on a deck that is
already level-short. **No swap.**

**Composition check.** The deck is a Giant beatdown list (Giant is the only real win condition;
Musketeer / Mini P.E.K.K.A / Archers / Minions support; Fireball is the only spell; 3.4 avg elixir is
normal for that plan). There is no structural hole an owned-card swap fixes — the missing pieces
(evolutions, heroes) are not purchasable. Keep the list and spend on levels.

---

## (b) Copy gap to the next level — per card

Gold prices from `docs/UPGRADE-PLAN.md`/context (9→10 = 8,000; 10→11 = 15,000 by Supercell's
Nov-2025 table, also shown on the card panel).

| Card | Rarity | Lvl | Have | Need | Short | Gold |
|---|---|---|---|---|---|---|
| Goblins | common | 9 | 0 | 800 | 800 | 8,000 |
| Archers | common | 10 | 206 | 1000 | **794** | 15,000 |
| Minions | common | 9 | 0 | 800 | 800 | 8,000 |
| Spear Goblins | common | 10 | 0 | 1000 | 1000 | 15,000 |
| Fireball | rare | 9 | 0 | 200 | 200 | 8,000 |
| Giant | rare | 9 | 0 | 200 | 200 | 8,000 |
| Mini P.E.K.K.A | rare | 9 | 0 | 200 | 200 | 8,000 |
| Musketeer | rare | 9 | 0 | 200 | 200 | 8,000 |
| **Total** | | | | | **4,194** | **78,000** |

- **Wildcards:** rare **95**, common **347**. Common shortfall 3,394 → **3,047 outstanding**;
  rare shortfall 800 → **705 outstanding**. Total **3,752 copies** still needed for all eight.
- **Gold is not the constraint:** 241,146 on hand is 3.1× the 78,000 full cost (and 241k−78k leaves
  well above the 20,000 reserve rule in `docs/DAILY-CYCLE.md`).
- **Floor to reach 2600–3000** (raise the six 9級 cards to 10 + Archers to 11; Spear stays 10):
  **3,194 copies, 63,000 gold**; after the 442 wildcards, **2,752 copies** outstanding. The full
  next-level plan adds Spear Goblins 10→11 (1,000 copies, 15,000 gold).
- **No card is copy-ready.** The closest is Archers 206/1000 (794 to go) — the ×200 claim moved it
  from 6/1000; every other card is at 0.

---

## (c) Fastest legal free-copy levers

| Lever | State today | Realistic yield | Notes |
|---|---|---|---|
| **Clan requests (7 h)** | **blocked — `無部落`** | 3 requests/day = **120 common/day** (40 each) or **12 rare/day** (4 each) | Join a clan first. Rare is the bottleneck: 705 remaining / 12 = **~59 days**; common 3,047 / 120 = **~25 days**. Request Giant (rare); use free drops for commons. |
| **Pass free tiers** | claim all; season timer | 1 crown = 1 tier claim, up to ~90 tiers/season; a full drain measured **+10,945 gold, +35 gems, CL 49→56, 100 rare wildcards, a dozen card stacks** (`DAILY-CYCLE.md`, `REWARDS-MAP.md`) | Best single rare-wildcard source (~100). Never the centre `領取獎勵` (paid) or x≥500 column. |
| **Lucky Loop** | one mystery chest per 20 crowns, then 1/day | ~**1 chest/day** at 20 crowns (≈7–10 matches at 2–3 crowns/win) | Drops are variable: one documented chest gave 900 common copies (`UPGRADE-LOG.md` 2026-12-20); can drop wildcards. Treat as ~1 card stack/day, rarity uncontrolled. |
| **Trophy Road 榮耀之路** | 2317 now — 2300 milestone just crossed; 2400/2600/2800/3000 ahead | permanent one-time milestones; each = one `選擇`/`收集` green button (cards / gold / wildcards / chest) | Entry verified 2026-12-29: **lobby `領取獎勵` bubble** opens the 榮耀之路 milestone list (arena header first, scroll down to platforms). The 遊戲模式 → 榮耀之路 card does NOT open it (falls back to lobby). Claims unlock sequentially: after each claim the next milestone's `收集`/`選擇` appears. |
| **Collection level** | **CL 219 → next milestone 220** | every 10 levels; observed CL-62 milestone = Bomb Tower ×20 + 20 common wildcards (`REWARDS-MAP.md`) | ~1 stack + ~20 wildcards per 10 CL; CL moves a level or two per claim pass → a milestone every several days. |
| **Shop** | free pack every ~12 h (2/day); 3 rotating packs | free: 600 gold or a few copies (2–10); paid packs: small, random copies for gold | Buy only deck-card packs; do not spend gems. |
| **Chests / crown chest** | timers | commons/rares per chest; claim on cooldown | `REWARDS-MAP.md` §5; contributes to the daily totals below. |

**Realistic totals:** with a clan, roughly **120–160 common + 12–15 rare copies/day**; without one
(today), free drops only — roughly **40–70 common + low single-digit rares per day**. Joining a clan
is the highest-leverage free action available.

---

## (d) Does 241k gold + 95 rare / 347 common wildcards change the next upgrade?

**No — the wildcards change nothing today, and gold buys no upgrade today.**

- Rare: all four rares are 0/200; 95 wildcards leave **105 short**. No rare upgrade.
- Common: Goblins/Minions 0/800 → 347 wildcards leave **453 short**; Spear Goblins 0/1000 → **653
  short**; Archers 206/1000 → **794 short**, so 347 common wildcards still leave **447 short**.
  No common upgrade from wildcards either.
- Therefore the wildcard pool does not complete a single card; **hold it** (it auto-applies at the
  upgrade prompt once copies are close, e.g. Giant at 105/200 + 95 wildcards).
- Gold cannot buy copies; the shop packs are small and random. **No purchase is productive today**;
  the 241k gold stays banked for the next copy-ready card.

**DO NOW**

1. **Hold gold** — no deck card is copy-ready (Archers 206/1000 is the closest; the panel's 升級
   15,000 is the next-level price, not an available upgrade). Re-check after each claim pass.
2. **Join a clan** and start the 7-hour requests: **Giant** (rare, win condition) first; the moment
   Giant reaches 105/200, use 95 rare wildcards to finish 9→10. If choosing commons instead,
   Goblins then Minions.
3. **Claim everything claimable:** Lucky Loop chests, pass free column, trophy-road milestones
   (2300 already crossed; 2400/2600/2800/3000 ahead), collection-level 220, shop free pack.
4. **Keep 20,000 gold reserve**; spend gold only on the equipped deck.
5. **Track:** record each upgrade in `docs/UPGRADE-LOG.md` and re-read the deck grid before spending.

**DON'T DO**

1. Don't swap any deck card for Mortar / Hog Rider / P.E.K.K.A / Skeleton Army / Guards /
   Three Musketeers / Royal Recruits — all are lower level than what they would replace.
2. Don't put gold into those off-deck cards; they cannot reach 9–10級 with their current copies.
3. Don't convert wildcards into a card that still cannot upgrade (all of them, today).
4. Don't upgrade Spear Goblins 10→11 next (1,000 copies for a 15,000-gold step); the six 9級 cards
   are the priority after Archers.
5. Don't touch the paid pass column, paid `選擇獎勵` tiers, or gems (915; reserve ≥380).

---

## (e) Trophy maths and the card-level floor

**Trophy rate.** Measured deltas at 1000–1300 were win **+29.6**, loss **−28.4**
(`UPGRADE-REVIEW-2026-12-18.md` §3c). Using that, and the symmetric ±30 case in brackets:

| Win rate | Net per match | Matches for +683 |
|---|---|---|
| 50% | +1.0 (+0.0) | ~683 (practically stuck) |
| 55% | **+3.9 (+3.0)** | **~175 (~228)** |
| 60% | **+6.8 (+6.0)** | **~100 (~114)** |
| 65% | +9.7 (+9.0) | ~70 (~76) |

**Current evidence:** the last two 30-match blocks on this 9–10級 deck were 17W–11L and 18W–12L
(~60%), after the 7–8級 deck had run 33–40%. So the account is currently on the **60% row:
~100–115 matches to 3000** if that rate holds. If it decays to 55%, it doubles to ~175–228; at 50%
the account oscillates (the earlier 1000→1300 work showed the same threshold).

**Step-up at 2600.** At the current +6.8/match, 2317→2600 takes **~42 matches**. If the win rate
falls to 55% once Arena 9's 10–11級 pool starts, the remaining 400 trophies take ~103 more matches —
**~145 total**. If it falls to 50%, 3000 is not reached. So the practical path is: take the first
copy-ready deck upgrade when it appears (none is available today — Archers is 206/1000), keep farming
copies, and do not push the 2600+ band on six 9級 cards.

**Opponent card level at 2300–3000 (estimate).** The repo stores opponent trophies, not opponent
card levels (`runs/results.jsonl` has `opp_trophies` only), so this is inferred from the arena/King
progression and the account's own blocks, not measured:

- 2300–2599 (Arena 8, King 8): mostly **9–10級**, 11s in the mix.
- 2600–2999 (Arena 9, King 9): mostly **10–11級**, occasional 12.
- Band average ≈ **10級**. The current deck at average **9.25** is at the bottom of the 2300 band;
  it is empirically good enough for ~60% there, but it is below the average of the 2600+ band.

**Card-level floor.** For 2600–3000, target **all eight ≥10級** (raise the six 9s; Spear already 10)
**plus Archers 11** — **3,194 copies, 63,000 gold; 2,752 copies after wildcards**. A 10–11級 deck is
the realistic floor for holding ~55–60% through Arena 9; staying at six 9s is where the 2600 wall
comes from. 3000 itself is reachable at 60% before the full floor is complete, but the odds of
holding 60% above 2600 without it are poor.

---

## Grounding

- Live state, deck grid, off-deck copy counts, wildcard stash: task context, 2026-12-29.
- Deck meta overlap: computed from `data/meta_decks.json` (358 decks: 0 share ≥4, 8 share 3).
- Meta win-rate finding: `docs/DECK-META-WINRATES.md` (156,160 battles).
- Copy/gold tables and rule (copies, not gold): `docs/UPGRADE-PLAN.md`, `docs/CARD-PLAN.md`;
  10→11 = 15,000 gold from Supercell's Nov-2025 table.
- Reward mechanics and measured claim values: `docs/REWARDS-MAP.md`, `docs/PASS-CHOICE-PLAN.md`,
  `docs/DAILY-CYCLE.md`, `docs/UPGRADE-LOG.md`.
- Trophy deltas and block history: `docs/UPGRADE-REVIEW-2026-12-18.md` §3c; block records from
  the task context.
