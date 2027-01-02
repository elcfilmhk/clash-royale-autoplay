# STATUS

## Weekly ladder review — 2026-12-27 (162 runs, 2,600 matches, 12-21 → 12-27)

- **Trophies 1,308 → 1,331** (19:00 read; highest read 1,457 on 12-22). Trace, first→last lobby read per day: 12-21 1308→1303 · 12-22 1336→1390 · 12-23 1393→1393 · 12-24 1366→1419 · 12-25 1332→1364 · 12-26 1303→1300 · 12-27 1300→1330. Reads never fall below 1,300, snap in ~30 steps, and three read 3,000 — the meter is still not a measurement.
- **Blocks per day:** 12-21 122–295 = 29.3% [25.1, 33.8] · 12-22 123–205 = 37.5% [32.4, 42.9] · 12-23 119–160 = 42.7% [37.0, 48.5] · 12-24 163–237 = 40.8% [36.0, 45.6] · 12-25 177–239 = 42.5% [37.9, 47.3] · 12-26 174–251 = 40.9% [36.4, 45.7] · 12-27 134–201 = 40.0% [34.9, 45.3] (day still running).
- **Pooled 1,012W–1,588L = 38.9% [37.1, 40.8]** — down from last week's 47.2%. Excluding 12-21's version sweep: 890–1,293 = 40.7% [38.7, 42.8]; 12-23→27 = 41.3% [39.1, 43.6]. Trend **down vs last week, flat inside the week** (42.7 → 40.0, all intervals overlap).
- **Merged this week: nothing.** `main` is still c570e2c (12-20). v9.13, v9.14 and v7.27–v7.30 exist only in the working tree and on branch `review/v727-live-snapshot`; every result row reports `build=c570e2c` because the field is the HEAD sha, so build attribution is impossible this week.
- **Upgrades: none — 0 levels, 0 gold.** No UPGRADE-LOG entry since 12-20 (gold last read 150,922; `data/collection.json` still carries the 12-19 144,697 snapshot); all 8 ladder-deck cards copy-blocked (closest Musketeer 16/20). Played deck (spear-giant) average **6.9 → 6.9** (55/8; Fireball 6, Giant 6, Musketeer 6 are the floor). No reward claim logged since 12-25 14:20, and every one read `claimed=nothing`.
- **Held across two blocks:** the 41% ceiling on the spear-giant base — v7.23 685 matches = 41.2%, v7.27 206 = 42.7%, v7.28 871 = 41.4%, v7.29 210 = 40.5%, v7.30 150 = 38.7%: pooled 874W–1,248L = 41.2% [39.1, 43.3] over 2,122 matches, spread 4 pp. Also the economics: wins +31.0 (n=702), losses −26.3 (n=618), so a 41% arm bleeds ≈ −2.8 a match; zero-crown losses 37% (568/1,551), unchanged from 34–37% on 12-19/20.
- **Refuted:** v7.29 cycle-at-eight (85W–125L = 40.5%, n=210, and 65 of 66 PUSH decisions still in the opening, one at 125.4 s); v7.30 defer-minor-defence (58W–92L = 38.7%, n=150); v9.13 early-cycle (21W–49L = 30.0%, n=70); v9.14 defend-first (6W–14L = 30.0%, n=20); and last week's "v9.12 holds at 47%" — v9.12 is 243W–347L = 41.2% over 590 on 12-19→21, with 12-21 alone at 29.3%.
- **Not working — arm tuning:** five knobs on one base, 2,122 matches, none above 42.7%; the 12-21/22 ten-match sweep (20 arms, 206 matches) scored 27.7%. Would change only on a pre-registered 60-match arm at ≥55% with CI lower bound >48%, or two consecutive 30-match blocks at that bar.
- **Not working — sensing as the lever:** `threats=0` fell from 80.3% of `[sense]` lines (12-19) to 34.7% (12-27) while the win rate stayed ~41%, so better danger detection alone did not pay. Would change if an arm with sensing frozen at today's coverage reached ≥45% or moved the first-tower-lost median later.
- **Not working — instruments:** the trophy meter reads 1,308 → 1,331 against ≈ −10,400 implied by 1,012×31.0 − 1,588×26.3, with 1,279 of 2,600 deltas unread; and the `~/.hermes/cra/daily/*.json` snapshots are written ~11:20 and never refreshed, covering 564 of 2,600 matches (46 / 59 / 18 / — / 7 / 7 / 9%; 12-24 missing). Would change when three consecutive days reconcile start + Σdeltas = end within ±30 and a day summary covers ≥95% of that day's rows.
- **Next week:** (1) freeze v7.28 as the only ladder version and run one pre-registered 60-match arm — prove ≥55% pooled (CI LB >48%) with ≥90% of the week's matches on one version; (2) fix the two instruments — prove three consecutive days of start + Σdelta = end within ±30 and day-summary ≥95% coverage; (3) unblock one deck card (Musketeer, 4 copies to go) — prove a logged upgrade and deck average ≥7.0.

## Weekly ladder review — 2026-12-20 (75 blocks, 710 matches, 12-14 → 12-20)

- **Trophies 1,036 → 1,336** (last stable read 18:34; peak 1,364). Trace: 12-14 unread · 12-15 no ladder · 12-16 1,090→1,179 · 12-17 1,060→1,070 · 12-18 1,022→1,064 · 12-19 1,064→1,162 · 12-20 1,162→1,336. Meter still wanders (day ranges 938–1,364) and Σdeltas (−2,275 over 199 of 456 rows) does not reconcile with the +300 move.
- **Blocks per day:** 12-14 2W–13L = 13.3% [3.7, 37.9] · 12-16 24–21 = 53.3% [39.1, 67.1] · 12-17 75–75 = 50.0% [42.1, 57.9] · 12-18 64–80 = 44.4% [36.6, 52.6] · 12-19 94–100 = 48.5% [41.5, 55.4] · 12-20 76–86 = 46.9% [39.4, 54.6] (block 16 was still running at 19:00).
- **Pooled 335W–375L = 47.2% [43.5, 50.9].** Trend **flat, drifting down:** first half of the blocks 47.9% [42.2, 53.7] vs second half 46.7% [42.0, 51.5]; first 15 blocks 46.7% vs last 15 47.6%.
- **Upgrades: 3 levels, 7,000 gold.** Battle Ram 7→8 (2,000) and Valkyrie 6→7 (1,000) on 12-18, Battle Ram 8→9 (4,000) on 12-19; gold 119,858 → 150,922. Played deck (spear-giant) average level **6.9 → 6.9**, unchanged; the levelled B deck moved 7.0 → 7.4 and was then dropped.
- **Held across two blocks:** the revert to spear-giant + v9.12 — 48.7% [44.7, 52.8] over 595 matches spanning 12-19 and 12-20. Also the 1,000+ trophy economics: wins +31.3, losses −27.4 (199 known deltas) — a 50% arm no longer gains.
- **Refuted:** v13.0 banked-wincon — 15W–23L (39.5%) over 4 blocks, and its "2× crowns in losses" (0.58→1.32 on block 1) fell back to 0.88 vs v9.12's 0.80 at n=22; ONNX units on — 2W–9L vs 6W–4L (threats 0.05→0.22, but defends doubled); battle-ram deck — 30W–47L (39.0%), including v14.0 2W–8L and v15.0 3W–6L.
- **Not working — arm tuning:** 63 v9.12 blocks, 710 matches, every variant inside 20–71%, none at ≥55% with a CI lower bound >48% over two consecutive 30-match blocks. Would change only on a pre-registered arm meeting that bar.
- **Not working — sensing:** 81.1% of 2,677 `[sense]` lines read threats=0 (mean 0.26). Would change with an ONNX arm paired with a defence budget, ≥55% over 60 matches.
- **Not working — the trophy meter:** −2,275 known Σdeltas against +300 on the meter. Would change when three consecutive days reconcile start + Σdeltas = end within ±30.
- **Next week:** (1) one pre-registered 60-match arm — ONNX units + a defence budget on spear-giant v9.12 — prove ≥55% pooled (lower bound >48%) and defends ≤1.5× the 8.9 baseline; (2) fix the trophy capture, then one clean 60-match baseline — prove start + Σdeltas = end within ±30 on three consecutive days; (3) stop 10-match blocks and per-block deck switching: either play the 7.4 B deck for a full 60-match block or close it in writing — prove a ≥55% block or a documented verdict.

## Weekly ladder review — 2026-12-13 (blocks from 12-09 to 12-13)

- **Trophies 698 → 1,036 (+338)**, peak **1,129** (Sat 23:41), −93 since. Block-start reads: 698 Wed · 630 Thu · 767→834 Fri · 781→1,129 Sat · 1,090→1,036 Sun.
- Three of the fourteen balances contradict the match record (630 after 698 at 46%; 781 after 834 at 47%; 666 vs 876 with no matches in between), so only the endpoints and the peak are defensible — not the per-block deltas.
- **Blocks, dumping off: 204W–206L = 49.8%** [44.9, 54.6] over 410 matches. Wed 23–27 (46.0 [33–60]); Thu 24–25 (49.0 [36–63]); Fri 40–39 (50.6 [40–61]); Sat 103–99 (51.0 [44–58]); Sun 14–16 (46.7 [30–64]).
- Trend **flat**: first six blocks 48.9% [42.6, 55.3] against last six 50.9% [43.5, 58.2] — +2.0 pp, intervals overlap.
- Excluded: loop7 8–22 (dump synchronous, 26.7%) and loop9 10–20 (dump queued, 33.3%) are instrument arms; their 46.7% control is loop8. Also a 4-match labelling abort.
- **Upgrades: one pass, 5 cards, 5,400 gold** — Mini P.E.K.K.A 6→7, Fireball 5→6, Knight 6→7, Spear Goblins 7→8, Minions 6→7; 12 rare + 72 common wildcards, gold 123,758→118,358.
- Deck average **6.5 → 7.0** (Fireball is not in the ladder deck). Giant 2/20 and Musketeer 3/20 still blocked with 0 rare wildcards left.
- **Held across two blocks:** trophies pay net-positive at 50% (+210 at 18–12, +125 at 15–15); and spikes regress — 8–1 "89%" and 18–12 "60%" both fell back to ~50% within 30 matches.
- **Refuted:** card levels as the lever (block 60's 55.0% [42, 68] did not replicate; the six blocks after it ran 44.8–59.3); v9.12 intercept-in-front (nine blocks, no separation from v9.8's 46.0%).
- **Not working — arm tuning:** 410 matches at 49.8%, every arm 44.8–60.0. Would change only on a pre-registered arm at ≥55% with CI lower bound >48% over two consecutive 30-match blocks; nothing has met that rule.
- **Not working — the hand reader:** margins 0.02–0.04 against a 0.12 gate, 5.7% of frames clearing it, cost-aware/ORB/tighter crops all worse. Would change at ≥70% slot accuracy on held-out labels, then a live block that moves.
- **Not working — the trophy and verdict meter:** +7 on a loss, −84 in one match, plus the three contradictions above. Would change when three consecutive blocks reconcile start + Σdeltas = end within ±30.
- Card-path baseline: **42 of 87 losses (48%) scored zero crowns** over the 162 matches whose result rows survive.
- **Next week:** (1) ship the learned hand reader behind a flag — prove ≥70% held-out slot accuracy, then 2×30 blocks with pooled CI lower bound >48%; (2) one pre-registered 60-match baseline, dumping off, lobby balance read at both ends — prove CI ≤ ±7 pp and Σdeltas reconciling within ±30; (3) unblock Giant and Musketeer via requests/chests — prove deck average ≥7.25 and zero-crown losses below 48%.

> **Current checkpoint — 2026-12-13.** See **`docs/ARCHITECTURE-2026-12-13.md`** for the current system design, the
> instrument costs (dumping frames halves the win rate; ONNX sensing costs 11 ms/frame), the measured state of hand
> identity (5.7% of frames clear the 0.12 gate; 7 of 8 clusters mix costs) and the restored `unit.onnx` /
> `side.onnx` / `number.onnx` that had been lost with a deleted venv — which is why `threats` was 0 in every frame.
>
> Ladder reality: nine arms land 46.5–55%, pooled clean blocks 42W–43L (49.4%), and trophies decouple from win rate
> (a win pays ~+30, a loss ~−1 to −21). 65% at 1,300 cannot come from more arm tuning.
>
> **Historical checkpoint — 2026-12-08.** The hand decoder was rebuilt from raw card artwork and merged (#10): the bot
> had been unable to name its own cards (216 of 229 decisions low-confidence) because the template sheet
> `autoplay/deck1.png` had been captured behind a card-info popup and, even recaptured, deck-screen crops did not
> match the battle hand. Low-confidence decisions fell **94% -> 17-29%**, elixir spend **125% -> 98-116%**, and the
> strategy finally executes. **Win rate is unchanged**: 20 matches 12W-8L, pooled with the first 10 (3W-7L)
> 15W-15L (50%), against 60% for the blind build — the gain is legibility, not wins.
>
> The first strategy experiment on that footing tested SUPPORT and **refuted it**: v9.5 (SUPPORT off) went
> 3W-7L against v9.4's 6W-4L over 10 matches each, with SUPPORT firing zero times in the arm (so the switch
> worked). Elixir overspend (115-121% of generated) survived both arms and is the next thing to test.
> Details: `docs/BLOCK-54-support-off-ab.md`.
>
> **Earlier checkpoint — 2026-12-07.** Best live streak remains **4**; M1 is not reached. The conservative
> default is **v9.1** because the card-cycle memory has not earned promotion. The shared placement-score fix,
> perception fixes, corpus placements, recording cleanup, and architecture plan are merged. V3 Step 1 is now
> implemented in `cr/` with sim/live observation parity checks in `tools/test_contract.py`; the old live path
> remains the production path. V3 Step 2 is implemented in `cr/league/` with paired side-swapped matches, ELO,
> Wilson intervals, and promotion gates. H4 is complete in `data/collection.json` with all 19 owned cards and
> copy counters. V3 Step 3 is implemented in `cr/belief.py`; its 200-match acceptance measured worst elixir
> error 0.001. Step 4 still needs sampled hidden hands materialised into a rollout that lets the existing
> reactive archetype opponents act. The v9.3 ten-match live block finished **4W–6L** with confirmed deploys
> averaging 22.7 against 57.2 attempts. Diagnosis showed name-dependent decisions running on ambiguous hand
> identity; v9.4 bypasses those rules and keys low-confidence learning by slot. The final 15-match validation
> finished **8W–7L** with **430 confirmed deploys from 509 attempts**: 28.7 confirmed and 33.9 attempts per match,
> or 84.5% confirmed. Failed attempts fell from 34.5 to 5.3 per match, `learned_floor` rejects fell to zero, and
> defence averaged 5.0 per match. Full evidence: `docs/BLOCK-52-v94-spear-giant-15-match.md`. The remaining
> blocker is the 79 residual unconfirmed attempts, dominated by no-spend gestures that retry at adjacent x.
> Sections below after `History` are the chronological evidence log, not the current summary.

> **Rewards update — 2026-12-06.** The account was leaving real rewards unclaimed because the automation
> tapped the **centre** `領取獎勵` on the Royale Pass (a *paid* chooser: `選擇獎勵` → `透過皇室通行券解鎖！`)
> while the **free claim is the small `領取` on the LEFT of each tier (x ≈ 141)**. One corrected pass claimed
> **+1,688 gold, +15 gems, Spear Goblins cards and 稀有魔法外卡 ×100**, and moved collection level **48 → 49**
> (gold 62,016 → 63,704, gems 270 → 285, crown badge 90 → 84). Full map, traps and verification rules:
> **`docs/REWARDS-MAP.md`**. That wildcard set is what unblocks Mini P.E.K.K.A, which gold alone could not.

## History

# STATUS — 2026-12-03 (evening)

One page of where this project is, what has been measured, and what is known to be unreliable.
Supersedes nothing — `docs/PLAN-v2.md` is the plan, `docs/experiments/2026-12-02-sim-lab.md` the raw log.

## 1. Headline

**3 consecutive wins on the ladder, achieved 2026-12-03** with `v6.3.0 cycle-only` + ONNX enemy-unit sensing:

| match | result | deploys | defends | damage (us / them) |
|---|---|---|---|---|
| 1 | win | 32 | 0 | 14,231 / 4,752 |
| 2 | win (+31 trophies) | 31 | 0 | 14,254 / 1,674 |
| 3 | win (+32 trophies) | 34 | 0 | 13,930 / 4,746 |

Log: `runs/series-v63-three-wins.log`. Cumulative live record: **12W–29L** (`runs/results.jsonl`), up from
3W–18L at the start of the work.

**Milestones (set 2026-12-03):** M1 = **5 consecutive wins** (best so far **3**), M2 = **7 consecutive wins**
after M1, with a weekly review between attempts. Live record per version now: v3.0.0 3W/6L, v5.0.0 1W/7L,
v6.1.0 1W/3L, v6.2.0 4W/1L, **v6.3.0 10W/4L** — 19W–33L overall.

The three wins came **without a single defensive play**. Cheap churn at 6 elixir beat every elaborate rule
set — which the simulator had predicted before it was tried live.

**Opponent-adaptive strategy: measured and rejected (2026-12-05).** With a new *reactive* archetype
opponent model, the deck read from revealed cards is accurate (92-100%, 100% coverage), and every
archetype-conditioned switch was still neutral or negative: cycle-only 76.7% → adaptive 62.0% vs beatdown
(p≈0.006), 85.3% → 82.0% vs air, 62.0% → 53.3% vs spellbait, 93.3% → 87.3% vs siege, 98.0% → 98.0% vs
cycle. Full table: `docs/experiments/2026-12-05-adaptive-opponents.md`.

## 2. What is in the repo now

| path | what it is |
|---|---|
| `autoplay/` | the pixel bot: `senses.py` (elixir/hand/HP bars), `onnx_units.py` (unit detection + side), `engine.py` (decision cascade), `strategy.py` (v1.0.0 → v6.3.0), `runner.py` (match loop), `__main__.py` (requires `--attended`) |
| `strategies/` | one JSON per version, v1.0.0 … v6.3.0 |
| `simlab/` | offline lab: `sim.py` (RoyaleSim wrapper), `runner.py`, `strategies.py`, `leaderboard.py` (+ history), `replay_opponents.py`, `search_policy.py`, `distill.py`, `exp1`–`exp5`, `review.sh` |
| `tools/` | `read_collection.py` (Vision OCR → card levels + copy counts), `collection_plan.py`, `export_strategies.py`, `replay_check.py`, `tower_probe.py` |
| `autoplay/live_state.py` | pixel state → RoyaleSim snapshot (`reset(spawns=, tower_hp=, elixir_milli=)`); 38 ms build, 0.5 ms/60 ticks |
| `autoplay/cell_planner.py` | rules pick the card, the simulator picks the cell — on by default in **v6.4.0** |
| `simlab/archetypes.py` | win rate per opponent deck type (air/swarm/building/beatdown/cycle/spellbait) |
| `data/` | `collection.json` (owned cards), `meta_decks.json` (358 Nov-2026 decks), plan outputs |
| `docs/` | `PLAN-v2.md`, `CARD-PLAN.md`, `LANDSCAPE.md`, `experiments/2026-12-02-sim-lab.md`, this file |
| `runs/` | every result row and series log, including the losses |

## 3. Findings that changed the approach (with the number that proves it)

1. **The live bot was blind.** On 35 frames recorded from a real match, `Senses.read` reported **0–1 enemy
   units** while the frame contained a P.E.K.K.A, a Musketeer and Goblins. Swapping in BuildABot's
   `unit.onnx` + `side.onnx` (16 classes, 416×416, onnxruntime) gives 5–13 troops/frame with a side each;
   the opponent's tower row is masked because it is reliably misread as a Knight/Giant.
2. **Speed mattered more than cleverness.** Three screencaps per action (decide + before + after) at ~1.0 s
   each, plus 1.4–1.6 s sleeps, capped the bot at **4.0 deploys/min** with elixir pinned at the cap. One frame
   per decision and 0.25 s pauses → **7–12 deploys/min**.
3. **The elaborate strategies lost to plain cycling.** Against 60 real human attack sequences in RoyaleSim:
   cycle-only **66.7%**, v5.0.0 **45.0%**, v6/v6.1/v6.2 **40.0%**. The live ladder agreed: v6.2 reached streak 2
   three times, v6.3 (cycle-only) reached 3.
4. **1-ply search is the strongest policy measured offline.** `simlab/search_policy.py` snapshots the battle
   (`Battle.save()`, 41 KB), reloads it into a worker `Battle`, rolls each candidate play 3 s forward, and
   scores tower damage + board presence. vs replay opponents: **86.7% at N=60** (5,519 damage dealt /
   2,320 conceded) against cycle 66.7% and v5 45.0%. **Never run on the tablet.**
5. **Distillation works for card choice, not placement.** 98.9% card agreement, 0.25 → 25% win rate, because
   regressing continuous x/y averages between lanes (4.6-tile error, lands on tower footprints).
   Fix direction: classify over legal tiles instead.
6. **Language models lose as players.** Local A3B 35B (0.58 s/decision) 0W–4L; 9B (2.3 s) 0W–3L; both with
   100% valid JSON. They are usable as offline critics/labellers, not as the live brain.
7. **"Adapt to the opponent's deck" does not pay on this deck.** Against five reactive archetypes (spread
   **36 pp** for cycle-only, 62.0-98.0 — versus 8 pp for the replay harness), a cost-weighted read of
   revealed cards is right 92-100% of the time, yet every tempo-neutral switch lost or tied. The oracle
   arm (true archetype from tick 0) is **worse** than the online read vs beatdown (50.7 vs 62.0): acting
   early on a deck read withholds the card that wins the midgame. Instrument: `simlab/opponents.py`,
   `simlab/exp6_adapt.py`.

## 4. Retractions — numbers that must not be quoted

- **Every simulator result measured before `fd8e078` is invalid.** `Sim.state()` was putting the engine's
  entity enum in `kind` where policies expect the card kind, so troops were invisible to every policy. That
  manufactured "the cascade collapses to cycling", "defence never fires" and "v6 beats v5 by 15 pp". After the
  fix, v5 ≈ v6 (69.2% vs 67.5%) and cycle-only scores 98.3% against the hand-written reference — which says
  more about the reference than about the policies.
- The "win rate" column in `replay_opponents.py` was meaningless until the `kind` fix; the damage-conceded
  column was always usable.

## 5. Known weaknesses / open issues

- **v6.8.0 clean live series: 9W/10L (47%), best streak 3.** Search-chosen placement works mechanically now
  (targets land at (200,837); the earlier 1W/9L is void — double-scaled coordinates). It is +7 pp on v6.3's
  40% but n=19, so it is **inside the noise band** and the all-or-nothing pattern is unchanged: wins deal
  ~14,240, losses deal exactly 0.
- **H1 (search survivability) passed offline**: score now includes HP still alive at the horizon;
  N=60 replay opponents gives 91.7% (55/1/4) with 5,495 dealt / 2,224 conceded, against 86.7% / 5,519 / 2,320
  before. Promoted as **v6.8.0** for a 40-match live test (see `docs/NEXT-STEPS.md`).
- **v6.7.0 fast-cycle (5.0 elixir) — rejected: 2W/5L.** Faster cycling did not lift the result above v6.3's 40%,
  so the rule family is treated as exhausted (see `docs/NEXT-STEPS.md`).
- **v6.5.0 (cycle + one-card emergency defence) — clean series 4W/10L, best streak 1.** The defence gate does
  not hold: `defends` ran at 70-80% of all deploys and the damage table shows why it matters — **every loss
  dealt 0 tower damage** (0 vs 4,746-14,698) while every win dealt 4,628-14,126. A policy that spends its
  elixir defending never builds the push that wins. v6.3 (no defence) remains the best live policy.
- **v6.5.0 first series, pre-fix: 2W/4L, but three of the six "matches" ended
  after 14-20 s with 4-5 deploys because the runner declared the match over on the FIRST frame with an
  unreadable elixir bar.** A deploy animation or a troop over the bar is enough to blank it, so `play_match`
  now needs four consecutive unreadable frames before it ends the match. That bug was silently shortening
  every defensive series, not just this one.
- **v6.4.0 cell search FAILED its first live match (0W/1L, 12 deploys, 0 damage dealt vs 14,667).** The
  planner collapsed onto a single forward cell (286,630) for every card, and the troops died before reaching a
  tower. Offline the same scoring scored 86.7% — against opponents that never punish — so the missing term is
  **survivability/time-to-tower**, not the search itself. M1 attempts continue on **v6.3.0** until that is fixed.
- **Search planner on the device is unproven**: it needs a simulator snapshot of a *pixel-sensed* state, and
  it only finds ~0.4 legal candidates per decision, so much of its edge is "concedes little".
- **Opponents in the replay harness cannot react** — they replay a human's sequence; the defence fallback is
  crude. Win rates there are a proxy, not a forecast. `simlab/opponents.py` now supplies reactive
  archetypes; use those for anything that claims to be opponent-aware.
- **Three harness bugs found 2026-12-05, fixed in `main`**: team 1's deploy band was clamped to `y >= 17.0`,
  which is water (`check_deploy` → 6), so those defence deploys were silently dropped (measured bands:
  team 0 `y 2-14`, team 1 `y 20-29`, `simlab/probe_legal.py`); two evaluation scripts counted the other
  team's win in the swap branch (`simlab/evalutil.py` is now the single implementation); and the engine has
  a side bias (same policy both sides: team 0 14/40, team 1 25/40), so only paired, side-swapped numbers
  count. Per-version tables recorded before this date may move by a few points.
- **Card levels**: Vision OCR reads the *numbers* (`tools/read_collection.py` — 6/6 cards on screen), but the
  grid renders card *names* as art only, so identity needs a one-time labelling of the crops in `shots/cards/`.
  Levels stay `null` in `data/collection.json` until that pass is done.
- **The account owns 8 cards**; the closest meta deck is 4 unlocks away
  (Giant/MiniPekka/Minions/Arrows + Witch/Bowler/Snowball/Graveyard) — see `docs/CARD-PLAN.md`.
- **ToS**: ranked automation is against Supercell's terms; `python -m autoplay` refuses to run without
  `--attended`, and there is deliberately no unattended/cron entry point.

## 6. How to reproduce / continue

```bash
# strategy review (paired, Wilson CI, appends history) — also the Monday 09:00 cron job
cd simlab && N_MATCHES=200 DELAY=30 python leaderboard.py

# real human opponents from the HuggingFace corpus
cd simlab && N_MATCHES=60 python replay_opponents.py

# the strongest offline policy
cd simlab && N_MATCHES=60 python search_policy.py

# the card plan
python tools/collection_plan.py            # --refresh to re-pull the 358-deck meta list

# live series (attended only)
CRA_ONNX_UNITS=1 python -m autoplay --version v6.3 --matches 3 --max-matches 8 --attended
```

## 7. Suggested next three moves

1. **Fix the cell score** before trying v6.4.0 again: add survivability (does the placed unit live past the
   horizon?) and forbid a single cell winning every card; then re-measure against v6.3.0's 10W/4L.
2. **Confirm the search planner at N=150** and inspect what it actually plays; keep it behind the flag until
   it earns its place on the paired interval.
3. **Label the collection crops once**, then levels flow into `data/collection.json` automatically.
4. **Start the card path**: unlock Witch/Bowler/Snowball/Graveyard (chests, not requests), then request
   BarbLog/Zap/Bowler every 7 h; upgrade win condition → spells → shared supports.

## Hand reading (2026-12-04)

Card **identity** in the battle hand is unresolved and is the current blocker, and the number below is worse than
the earlier note claimed.

Slot **positions** are fixed: card centres are 256/396/540/676 (card body y 1112-1268), measured by profiling the
recorded frames — NOT by tapping. A tap sweep cannot find centres, because any tap inside a card plays it. The old
constants 200/340/480/620 were the cards' left edges.

With the corrected geometry the reader produces four DISTINCT names in 7 of 12 frames (1/12 before). **Distinctness
is not correctness**: it is guaranteed by the injective decoder, and a separately measured ambiguity test shows
**9 of 12 frames are ambiguous** — the best and second-best injective assignments are within 0.15 of each other
(the assignment scores 0.5-2.2 out of a possible 4.0). So on most frames the identity is close to a coin flip, and
there is no ground-truth accuracy number for it anywhere. Numbers: [`docs/HAND-READER.md`](HAND-READER.md).

## 2026-12-04 — the actuator is fixed; the strategy question is answered by re-measurement

Three things were measured today, in this order, one match or one invariant at a time.

**1. Deploy reliability (the actual "you cannot put the card down" bug).** Slot centres were the cards' left
edges (200/340/480/620) instead of their centres (256/396/540/676, card body y 1112-1268). Identity validity on
12 recorded frames went 1/12 -> 7/12 with the same matcher; the injective decoder then makes four distinct names
certain by construction, which is a property of the decoder, not an accuracy measurement (see the ambiguity result
above: 9/12 frames are ambiguous). Deploy verification was rewritten: hand-advanced -> elixir-drop -> one retry at
x+-18 -> give up; unreadable elixir no longer retries blind (it used to spend a second card when the first had
already played), and a pending created with tries=1 had been disabling the retry entirely.

Honest status of that verification: the elixir-drop branch has fired on only 8 of 434 logged verdicts, so in
practice 98% of "confirmed" deploys rest on the slot's name changing — i.e. on the identity reader, which is the
weak part. Best measured match: 25/25 confirmed, 0 give-ups; worst in the same folder: 5 give-ups, and one run
retried 3 of 4 deploys.

**2. Placement is aligned to the instruction.** Per-deploy audit (aim vs nearest genuinely-new unit, with role
checks): lane 25/25 correct, depth 25/25 within 120px. Raw pixel offsets (median ~90-140px) are dominated by
walk-off during the 0.7s frame and by multi-unit cards, and are not a misplacement figure. Video of what the bot
saw, annotated with aim and landing: runs/review-*.mp4.

**3. The strategy was the other half of the problem, and v7.5 is a negative result.** Measured from the dumped
frames: v7.3 put our units on the enemy half in 1 of 102 and 2 of 117 frames - it never contested, so 0 damage
was structural, not bad luck. v7.5 moved the ranged cycle cards from y=1047 to y=760 to fix that and made it
worse: one match, 13 deploys, 0 frames across the river, 14,691 conceded (three towers). Reverted.

**Re-measured with the fixed actuator: v6.3 (cycle-only, no defence) wins again** - 25 deploys, 0 defends, 4,616
dealt and 0 conceded, lane 25/25. That is consistent with the whole session's evidence: every defence-heavy
variant loses, and the churn policy is the only one that has ever produced a live streak.

## 2026-12-05 — defence was the lever; placement, elixir and idle time were not

Five-match ladder series, one change at a time, with the same deck and the verified actuator.

**v7.6 with the review fixes — 1W-4L, and the fixes all worked.** Giant depth 16/16 pushes at (400,754) instead of
(400,940) behind our tower; idle reduced to a single 13.5 s gap (was 12-40 s silences covering 43% of every match);
elixir 80 generated / 80 spent (100%), 3% leaked. Three of the four losses still scored **zero crowns** and every
loss logged `defends=0` — not because sensing failed, but because `defence_enabled=False` in the strategy.

**v7.8 (defence on, one change) — 3W-2L, defence firing 8-21 times per match.**

| # | result | defends | crowns ours / theirs |
|---|---|---|---|
| 1 | win | 21 | 2 / 1 |
| 2 | loss | 11 | 0 / 1 |
| 3 | loss | 14 | 1 / 2 |
| 4 | win | 8 | 2 / 1 |
| 5 | win | 10 | 1 / 0 |

Zero-crown losses went from 3 of 5 to 1 of 5. n=5, so this is a promising single series, not proof — but it is the
first change this session that moved the outcome after four that did not (placement depth, hand geometry,
elixir accounting, idle/wincon hold).

**Retractions carried forward:** `gold ours/theirs` is a crown-PIXEL count (~4,800 per crown), not damage; the
simulator is not a usable gate at level 11 versus the account's levels 1-3 (it produces 0/60 zero-damage matches
where live produces 8/13).

### Retraction: defence is NOT confirmed as the lever

The 5-match v7.8 series (3W-2L) did not replicate. A 10-match confirmation run of the same config came back
**3W-7L**, so the combined record is **6W-9L = 40%, 95% CI [15%, 65%]** — statistically indistinguishable from
v6.3's ~50%, and the interval is wide enough that neither "defence helps" nor "defence hurts" is supported.

Defence did fire throughout (6-21 per match in every series), so this is not the earlier `defends=0` config bug.
What persisted is the real signature: **6 of the 7 losses in the confirmation run scored ZERO crowns** while
conceding one to three towers.

Standing conclusion after five changes this session: hand geometry, placement accuracy, elixir accounting, idle
time and defence have each been fixed or enabled and verified, and none of them moved the win rate beyond noise.
The constant across every loss is that the bot's units die before reaching a tower.

### v7.10 was a regression: 0W-5L, zero crowns in every match

The defensive-posture rule (suppress attack when a princess tower is below 75%) was added because both v7.9 losses
were 3-crown losses while pushing. It went **0W-5L** and scored **ZERO crowns in all five matches** (conceded 1-3
each): with the attack modes suppressed the bot still lost the tower trades, it just stopped contesting anything.

That is a clean falsification: for this deck at these levels, defending-only does not hold a tower. The rule is kept
in the registry as a documented negative result and v7.9 is the default again.

Sequence for the adaptive line, all measured: v7.9 3W-2L -> v7.10 0W-5L. Neither is a 5-win streak; v7.9 remains the
best adaptive config and needs replication with recordings.

### Three additions from replay review measured WORSE, and the reason is the account, not the policy

Jerry reviewed three replays and asked for: Arrows on swarms, spells to finish a low tower, and grouping the push
when troops are already across the river. Each exposed a genuine perception bug and each was implemented:

  Arrows on swarms   -> spells were off only by inheritance from v6.3; ONNX finds 17-20 units on single frames
  finish spells      -> senses discarded every tower with a bar < 40 px, i.e. every tower worth finishing
  combo across river -> support target was clamped to y >= 700, so reinforcements landed 270 px behind the push
  (found later)      -> the tower detector reported FOUR bars on a three-tower board, incl. an 88 px bar

Measured, six matches each, recording on:

  v7.9  (modes + support)          3W-3L   (and 3W-2L, 3W-2L earlier)  = 9W-7L = 56%
  v7.13 (+ spells + finish + combo) 1W-5L
  v7.14 (v7.13, real tower bars)    0W-6L

So the behaviours Jerry correctly identified as missing made the bot worse when enabled. Reverted to v7.9.

**Why: the account owns 10 of 123 cards, at levels 1-3** (data/collection.json, observed 2026-12-04). The deck runs
Archers 1, Minions 1, Arrows 1, Knight 2, Giant 3, Musketeer 3, Fireball 3, Mini P.E.K.K.A 3. A level-1 Arrows does
not clear a level-9 swarm, and a level-1 Minions dies to any tower shot. At ~2,900 trophies the opposition is far
past this.

The loss signature has never changed across seven configurations: **0 crowns, one tower conceded.** The bot defends
to roughly par and cannot convert, which is what a 3-6 level gap does. No decision-layer change fixes it.

### Closed-loop control measured as a loss, and the placement alarm was a phantom

The placement audit reported median 292 px (7 tiles) and 51% lane=WRONG across 135 deploys, which looked like the
explanation for seven configurations failing to score. It is not - the audit's "land" reading was detecting the
KING TOWER BAR at (397,1077) as a freshly spawned unit, on card after card, and comparing it with the aim point.
Two different cards reported landing at exactly the same coordinates, which is impossible for a real spawn.

Root cause fixed: unit detections are now bounded to 260 <= y <= 1030. The king tower bar sits at y~1077.

Closed-loop control (CRA_CLOSED_LOOP=1), which previously measured 0.24 tiles of placement error, ran six matches
under the same strategy: **0W-6L**, with deploys down to 9-13 per match and **45-50% of generated elixir left
unspent** - the control loop spends frames refining a gesture while the elixir bar caps. So accurate placement does
not help if the bot cannot afford to act often enough.

Reverted to open-loop v7.9: 12W-10L = 55% [34,75] over 22 matches, the best measured configuration.

### Deck swap attempt failed and left the deck one card short - manual fix needed

Goal was Arrows (level 1) -> Goblin Hut (level 3) to test the only remaining lever with a mechanism behind it.

What worked: reading the deck grid by ORB against official art (tools/match_cards.py named all 8 slots, 42-117
matches, margins 12-82), locating the Arrows slot and opening its detail panel.

What did not: the card picker. It exposes no text (art only), its tiles are cut off at the bottom edge (126x113
visible) so ORB matching scores below threshold, and OCR reads only tab labels. Tapping blind added nothing and
removed the card instead: the deck is now SEVEN cards and the game silently refuses to start a battle - tapping
對戰 does nothing, no warning. The bot reports "could not start a battle".

Lesson for the tooling: deck editing needs its own capture path (scroll the picker fully into view, then match), not
blind taps. Do not tap positions inside the picker without first identifying the card.

Restore by hand in-game (收藏 -> 牌組 -> the empty slot -> pick any owned card), or say which card to slot in.

### Upgrade pass (partial) and the deck blocker, 2026-12-05

Upgrades applied through tools/upgrade_deck.py: **2 cards**, gold 61,436 -> 61,236 (reward gold from the 皇室分紅
claim made the spend possible). Verified only what is verifiable - the gold delta and the deck-grid badges (one slot
now reads 5級). The tool's per-card report is NOT trustworthy: it printed "level 4 -> 4 UNVERIFIED" and
"level 1 -> 5 OK", which cannot both be right; its verification path misreads the screen and needs fixing before the
next card upgrade.

Deck is still SEVEN cards, so the game refuses to start any battle: tapping 對戰 raises
`你的出戰牌組中需要有8張卡牌！` and the bot logs "could not start a battle". This is my error from the earlier swap
attempt and it needs one manual tap in game (收藏 -> 牌組 -> empty slot -> pick any card).

Also learned: the card picker rendered a completely blank list until the app was force-stopped and relaunched, so a
blank picker is a rendering bug, not an empty collection. Even after the restart the picker's thumbnails are ~70 px,
too small for the ORB matcher (best template score 0.51) - deck editing needs a dedicated capture at native scale.

### 10-match v7.9 series with the restored deck: 5W-5L (games 3-5 were a 3-win streak)

Crowns per match (gold ours/theirs, ~4800/crown): 0/1, 0/1, 2/1, 3/2, 1/0, 0/1, 2/1, 0/3, 0/3, 2/1.
Every loss again scored ZERO crowns; every win scored 1-3. Aggregate v7.9 is now 22W-18L over 40 = 55% [40,70].

Mode mix separated the losses from the wins: the two opening losses had ZERO Giant pushes (24 and 22 deploys, all
defence and cycling), while every win contained at least one push or a heavy defensive match. Game 8 lost 0-3 with
only 14 deploys and game 9 collapsed at 4 deploys - a stall, not a strategy loss.

P(5 straight wins) at 55% = 5.0% per 5 games, so the streak requirement is a lottery until the win rate moves.

### 2026-12-29 — 榮耀之路 claim sweep, v7.33 arm and a maintenance pause (STATUS highlight)

- **Claims:** the lobby `領取獎勵` bubble turned out to open the **榮耀之路 (Reward Road)** milestone list
  (green `收集`/`選擇`/`領取` buttons unlock one after another as you claim). 12 rewards claimed in one pass —
  gold ×4,000 ×3, 迫擊炮 ×300, 野豬騎士 ×50, 三個火槍手 ×60, 皮卡超人 ×3 + ×3, 骷髏軍團 ×3, 骷髏守衛 ×5,
  皇家衛隊 ×300, rare wildcards (+10 → 95/200), an emoji — then the collection track (CL 200/210) paid
  巨人 進化解鎖 (進化碎片 6/6), 皇家衛隊 ×750 and 普通魔法外卡 ×20 (common 327 → 347/800); overflow turned into
  弓箭手 ×200. **CL 184 → 219**, gold 202,791 → 241,146, gems 915, trophies 2286 → 2317.
- **Deck re-read (no upgrade possible):** Goblins 9級 0/800 · Archers 10級 206/1000 · Minions 9級 0/800 ·
  Spear Goblins 10級 0/1000 · Fireball 9級 0/200 · Giant 9級 0/200 · Mini P.E.K.K.A 9級 0/200 ·
  Musketeer 9級 0/200. Every card is still copy-blocked; gold held, wildcards held.
- **Ladder (v7.28.0):** 6 blocks, **89W–88L (50.3 %, n=177, CI 43.0–57.6)** — same as v7.27 (42.7 %, p=0.15).
  Team-3000 review says the binding constraint is card levels / early losses, not a policy constant.
- **New arm v7.33 `defend-nearest-first`:** one field `defend_lane_mode="nearest"` — DEFEND answers the lane
  whose closest threat is nearest our tower (max y) instead of the widest lane (see `docs/RESULT-v733.md`).
  Started 15:03; **9W–9L in 18 results** before the game dropped at 16:22 for a live-server maintenance break
  (in-game banner `Maintenance break … Soon!`, later `Estimated time 15m`); matches 19–27 got no result.
  Runner killed 16:27, watcher polling for the lobby to return.
- Also verified: a stray lobby tap can open a `選卡對戰` draft match (recover with `am force-stop` ×2 + ~100 s
  + relaunch); the trophy-road entry is the lobby bubble, not 遊戲模式 → 榮耀之路.

### 2026-12-29 evening — v7.33 killed, v7.28 resumed, another 榮耀之路 sweep

- After maintenance (lobby back 18:07): run7b (v7.33, 10 results) 6W–4L, block 8 (v7.33, 30) **10W–20L
  (33.3 %)**, trophies 2386 → 2300. Pooled v7.33 **25W–33L (43.1 %, n=58)** → **arm killed**, reverted to
  v7.28.
- **Block 9 (v7.28, 30 matches): 18W–12L (60.0 %)** — trophies **2300 → 2517 (+217)**.
- Post-block claim sweep: 榮耀之路 2400 `選擇` → 冰雪精靈 ×300; 2450 `收集` → 資源卡 金幣 +4,160 (plus a
  chest: 騎士 ×169, 野豬騎士 ×35, 巨型雪球 ×1, 骷髏軍團 ×2); 2500 `收集` → 金幣 ×4,000 + 寶石 ×150;
  collection 220 claim → 寶石 ×50. **CL 219 → 221; gold 249,306; gems 1,115; trophies 2517.**
- **Block 10 launched (v7.28, 30 matches)** — runner 33751, log `2026-12-29-ladder-run10.out`.
- **Block 10 finished 00:00 (12-30): 12W–18L (40.0 %)** — trophies **2517 → 2347 (−170)**. Blocks 9+10
  (v7.28, 60 matches) = 30W–30L (50.0 %).
- **Block 11 launched 00:02 (12-30, v7.28, 30 matches)** — runner 40172, log `2026-12-30-ladder-run1.out`.
  Lobby at hand-off: 2347 trophies, gold 249,306, gems 1,115, CL 221.
- **Block 11 finished 01:40 (12-30): 9W–20L (31.0 %)** — trophies **2347 → 2301**. Blocks 10+11 (60 matches,
  v7.28) = **21W–38L (35.6 %), net −216 trophies** → the TEAM-3000 stop/go rule (abandon if net ≤ −30 over
  the last 60) is **breached; block 12 NOT launched** — campaign paused pending a new lever (clan join /
  card levels / claims).
  Overall 2026-12-29→30 ladder on v7.28: blocks 1–6 89W–88L, block 9 18W–12L, block 10 12W–18L, block 11
  9W–20L.

### 2026-12-30 02:xx — the account IS in a clan; Giant card request submitted

- The TEAM-3000 deck report said the account is `無部落` (no clan) → request lever blocked. Live read of
  the lobby header and 社交 → 聊天 disproves that: the clan line reads **POWER AUTISM** (clan chat active,
  members online). `部落戰` training day also running.
- 社交 → 聊天 → `請求卡牌` opens the `選擇您想要卡牌` grid (捐贈 / 換卡 tabs). Budget line: "8階競技場可請求
  捐贈卡牌數：30張普通卡或3張稀有卡". Selecting a tile shows `資訊` and `請求`; card names appear in the
  selection strip (OCR: 迫擊炮 / 瓦基麗武神 / 火球 / 飛行器 / 迷你皮卡 / 骷髏飛龍 / 加農砲 / 萬箭齊發 /
  法師 / 哥布林小屋 / 哥布林牢籠 / 巨人).
- **Giant (巨人, rare, 9級 0/200) located and requested** — chat now reads `正在請求捐贈！ 您有：0/200
  … 6小時59分鐘` (7 h cooldown started, 3 rare copies per request).
- Also claimed the refilled **Lucky Loop 20/20** on the pass → 迫擊炮 Mortar copies (501/2 可以升級).
- State: 2301 trophies, gold 253,531, gems 1,115, CL 221; no runner; ladder blocks still paused at the
  stop/go breach.

### 2026-12-30 morning — blocks resume (user decision), Giant donation arrived

- 07:19 block 12 (v7.28, 30 matches) launched after the user asked why the loop was stopped; **11W–19L
  (36.7 %)**, trophies 2301 → 2300.
- Clan chat: **Giant donation received — `您有：1/200`, `收到卡牌：1/3`** (1 of the 3 requested rare
  copies arrived within ~7 h). Request cooldown expires ~09:05.
- 09:0x block 13 launched (v7.28, 30 matches) — runner 58620, log `2026-12-30-ladder-run3.out`.

### 2026-12-30 late morning — block 13 16W–13L (55 %), Giant requested again, block 14

- **Block 13 finished 10:40: 16W–13L (55.2 %, 29 results)** — trophies **2300 → 2391 (+91)**. First positive
  block since block 9.
- Pass: Lucky Loop already drained (resets 6h15m) — no claim.
- **Giant requested again** (~10:50, cooldown now 6h59m); clan chat had delivered 1 of the previous 3
  (`您有：1/200`, `收到卡牌：1/3`).
- **Block 14 launched 10:5x** (v7.28, 30 matches) — runner 65739, log `2026-12-30-ladder-run4.out`.
- **Block 14 finished 12:30: 13W–17L (43.3 %)** — trophies **2391 → 2327 (−64)**. Blocks 13+14 = 29W–30L
  (49.2 %, n=59).
- **Block 15 launched 12:30** (v7.28, 30 matches) — runner 72895, log `2026-12-30-ladder-run5.out`.
- **Block 15 finished 14:10: 15W–15L (50.0 %)** — trophies **2327 → 2381 (+54)**. Blocks 13–15 = 44W–45L
  (49.4 %, n=89).
- **Block 16 launched 14:12** (v7.28, 30 matches) — runner 79314, log `2026-12-30-ladder-run6.out`.
- **Block 16 finished 15:41 (12-30): 11W–19L (36.7 %)** — no blocks Dec 30 evening / Dec 31 until 20:00.

### 2026-12-31 20:0x — game required an update; updated via Play Store; smoke test; block 17

- Tablet sat on Google Play: `有可用的更新 / 如要使用此應用程式，請下載最新版本` → tapped **更新** (48→75 MB
  download, install ~20:02). Game launched to the lobby afterwards.
- New-version lobby: **2397 trophies**, gold **259,706**, gems 1,115, CL 221, clan POWER AUTISM, pass
  `17/20` crowns; lobby layout shifted slightly (`對戰` big button now at y≈1023, was 1045; new tiles
  `活動`, `每日額外獎勵`; `皇室通行券` unchanged 579,223; result `確定` still 517,1216).
- **2-match smoke test** on the updated client (`2026-12-31-ladder-run1.out`): **1W–1L**, both matches
  started and were recorded → bot still works after the patch (also opened the post-win chest chain:
  金幣 ×5,200 + 拼圖 普通 驚喜登場 已解鎖; gold → 259,706).
- **Block 17 launched 20:1x** (v7.28, 30 matches) — runner 8860, log `2026-12-31-ladder-run2.out`.
- **Block 17 finished 21:55: 15W–15L (50.0 %)** — trophies **2397 → 2605 (+208)**; the updated client credits
  more than +30 on some wins (streaks/extra-reward) — lobby read 2605 (and CL 221 → 227 from the chest).
- New-version claims at the boundary: `驚喜登場` puzzle event (`領取` green button) → **普通魔法外卡 ×200**
  (stash 347 → **547/800**); post-win chest 金幣 ×5,200 + 拼圖 普通; gold 263,931, gems 1,115, CL 227.
- `領取獎勵` lobby bubble on the patched client = the 9階競技場 (2600) arena preview, not a claim.
- **Block 18 launched 21:5x** (v7.28, 30 matches) — runner 37675, log `2026-12-31-ladder-run3.out`.
- **Block 18 cut at 22:57 by an adb daemon death** (`adb: cannot connect to daemon` / libunwind): 17 results,
  **8W–9L**; dismiss → lobby **2632 trophies** (2605 → 2632), gold 263,931, gems 1,115, CL 227.
- Fix: `pkill -9 -x adb` → `adb start-server` (first retry failed `AdbConnectionError: Connection refused`,
  logged `2026-12-31-ladder-run4.out`); **block 19 launched 23:2x** (v7.28, 30 matches) — runner 47597,
  log `2026-12-31-ladder-run5.out`.
- **Block 19 died at 23:25** (3 min in, 0 results): adb server crashed again right after USB attach
  (`libunwind: stepWithCompactEncoding - invalid compact unwind encoding`, `adb: cannot connect to daemon`);
  adb 37.0.1 at /opt/homebrew/bin/adb, the only adb on the box. A restart (`adb start-server`) held for
  ~3 min then died again — a recurring instability tonight.
- Dismissed the leftover `獲勝者 -29` result → lobby **2603 trophies** (2632 → 2603), CL 227.
- **Block 20 relaunched 23:27** after an adb restart (v7.28, 30 matches) — runner 48083, log
  `2026-12-31-ladder-run6.out`; alive and playing at 23:29.
- **Block 20 died 23:37 after 2 results (1W–1L)** — adb daemon crash #4 tonight; result screens left
  at 2603 → 2601 trophies.
- **Root cause + fix (adb 37.0.1 on macOS 27.2.1)**: the Homebrew adb (37.0.1-15733141, the only adb on
  the box) crash-loops (`libunwind: stepWithCompactEncoding`) about once a minute, which killed a runner
  every time. Downloaded **platform-tools 35.0.2** from dl.google.com →
  `~/bin/platform-tools-35/adb`; killed the 37.0.1 daemon, started the 35.0.2 server; it held steady for
  1.5+ min under a shell-echo loop and then through block 21's start. Also tried `adb tcpip 5555` +
  `adb connect 192.168.1.76:5555` (works, `shell echo ok`) but the daemon restart loses the TCP entry.
- **Block 21 launched 23:45** with `PATH=$HOME/bin/platform-tools-35:$PATH` (v7.28, 30 matches) — runner
  50478, log `2026-12-31-ladder-run7.out`; lobby was 2601 trophies, CL 227, pass 20/20 crowns.
- **Block 21 finished 01:28 (Jan 1): 18W–12L (60.0 %, n=30)** — first full block with no adb crash (the
  35.0.2 server ran 1h47m straight). Trophies **2601 → 2816 (+215)**; lobby gold 281,531, gems 1,115, CL 230.
- Claimed the 卡牌收藏等級 milestone (`領取` → 普通魔法外卡 ×20; stash 547 → **567/800**); CL badge 230.
- **Block 22 launched 01:29** (v7.28, 30 matches; runner 64579, log `2027-01-01-ladder-run1.out`, start
  trophies 2816).
- **Block 22 finished 03:10: 13W–17L (43.3 %)** — trophies **2816 → 2708 (−108)**; lobby gold 281,531, CL 230.
  Blocks 21+22 = 31W–29L (51.7 %, n=60) — the +215/-108 swing is variance on a ~50 % base, not a trend.
- **Block 23 launched 03:12** (v7.28, 30 matches) — runner 77912, log `2027-01-01-ladder-run2.out`.
  adb 35.0.2 server still up (3h50m across blocks 21–22, zero crashes).
- **Block 23 finished 04:54: 13W–17L (43.3 %)** — trophies **2708 → 2632 (−76)**; lobby gold 281,531, CL 230.
  Blocks 21–23 = 44W–46L (48.9 %, n=90) — the post-update bump faded; rate is back at the plateau.
- **Block 24 launched 05:00** (v7.28, 30 matches) — runner 91968, log `2027-01-01-ladder-run3.out`.
- **Block 24 finished 06:38: 13W–17L (43.3 %)** — trophies **2632 → 2624 (−8)** (lobby later read 2630).
  Blocks 21–24 = 57W–63L (47.5 %, n=120).
- **Clan request attempt (06:40–06:47) — NOT submitted.** 社交 → 聊天 → 請求卡牌 → `選擇您想要卡牌` grid
  (`9階競技場: 30 普通或 3 稀有`), sub-tabs 捐贈 / 換卡; the tile-selection strip OCR'd ~20 rare names
  (法師, 瓦基麗武神, 迫擊炮, 骷髏飛龍, 地獄之塔, 火箭, 三個火槍手, 加農炮, 炸彈塔, 骷髏墓碑, 哥布林小屋 …)
  after ~85 taps but never 巨人 or any `巨`/`臣` token. Chat also shows a clanmate request
  (`您有 459/20`, 收到卡牌 0/20). Aborted without tapping 請求 — the giant tile needs a different finder
  (art match or tapping while reading the strip with fuzzy OCR) before the next request.
- **Block 25 launched 06:47** (v7.28, 30 matches) — runner 7559, log `2027-01-01-ladder-run4.out`,
  start trophies 2630.
- **Block 25 finished 08:33: 17W–12L (58.6 %, 29 results)** — trophies **2630 → 2751 (+121)**; lobby gold
  281,531, gems 1,115, CL 230 (the 08:00 `cra-daily-upgrade` cron ran ok; no visible change).
  Blocks 21–25 = 74W–75L (49.7 %, n=149) — still a coin flip over five blocks.
- **Block 26 launched 08:37** (v7.28, 30 matches) — runner 21749, log `2027-01-01-ladder-run5.out`.
- **Block 26 finished 10:12: 15W–15L (50.0 %)** — trophies 2751 → 2704 (−47).
- **Upgrade attempt (10:15–10:20), user-requested ("take point 2: upgrade cards") — 0 upgrades, nothing spent.**
  - 牌組 grid (2×4): row1 **Goblins 9級 0/800 · Archers 10級 1406/1000 · Minions 9級 0/800 · Spear
    Goblins 10級 0/1000**; row2 (rares) **9級 0/200 · 9級 4/200 · 9級 0/200 · 9級 0/200**.
  - `tools/upgrade_deck.py` dry run and live read match: only Archers flagged UPGRADEABLE (1406/1000).
  - 資訊 panel for Archers: **已進化** (進化所需次數 2), 星光等級2 (10000), **升級 button 15,000 gold — grey**;
    tapping it raised toast **`您需要1000張卡牌才能升級！`** → the 1406/1000 counter is NOT spendable copies
    (it is the 已提升/star progress), so **no deck card is copy-ready**.
  - Wildcards: 普通 **567/800**, 稀有 **95/200** → 567 < 800 (common 9→10) and 95 < 196 (rare) — no deck
    card can be completed with wildcards either. Gold 281,531, gems 1,115 unchanged (verified after).
  - Levers that actually move it: CL milestones 240/250/260 (+普通魔法外卡 ×20 each), Lucky Loop, 拼圖
    events, clan requests (3 rare / 7 h — tile-finder still needed), shop offers.
- **Block 27 launched 10:20** (v7.28, 30 matches) — runner 35888, log `2027-01-01-ladder-run6.out`.
- **Block 27 finished 12:04: 16W–14L (53.3 %)** — trophies **2704 → 2649 (−55)**; lobby gold 281,531, CL 230,
  no claimable greens. Blocks 21–27 = 105W–104L (50.2 %, n=209).
- **Block 28 launched 12:07** (v7.28, 30 matches) — runner 50956, log `2027-01-01-ladder-run7.out`.
- **Block 28 finished 13:49: 14W–16L (46.7 %)** — trophies **2649 → 2660 (+11)**; blocks 21–28 = 119W–120L
  (49.8 %, n=239).
- **Shop-with-gold errand (13:50–14:00, user asked "use gold to buy cards") — no gold card offers exist in
  this build.** 商店 (bottom-left from lobby) shows only **HK$** bundles, no 每日卡片 tab and no tabs or
  chevrons on the screen: 皇室特惠 HK$58 (Cannon ×3700 + 500 gold + 25 gems), 升級特惠 HK$15 (25,000 gold /
  1,000 gems / 1,000 blue / 250 orange wilds) and HK$38 (250,000 gold), 遞增特惠 HK$8 / 15 / 28,
  打造你特惠 HK$48. Scrolling = more HK$ bundles; horizontal swipe switches the bottom tab (牌組), not
  shop pages. Lobby left tiles: 迷你通行券 (免費 gold track + HK$15 升級版), 遞增特惠, 打造你特惠.
  → gold (281,531) cannot be converted into cards here; it only pays the 升級 once copies suffice.
- **Block 29 launched 14:01** (v7.28, 30 matches) — runner 65715, log `2027-01-01-ladder-run8.out`.
- **Block 29 finished 15:40: 17W–13L (56.7 %)** — trophies **2660 → 2720 (+60)**; lobby gold 281,531, gems
  1,115, CL 230, pass 20/20 crowns, no claimable greens. Blocks 21–29 = 136W–133L (50.5 %, n=269).
- **Block 30 launched 15:44** (v7.28, 30 matches) — runner 79071, log `2027-01-01-ladder-run9.out`.
- **Block 30 finished 17:25: 18W–12L (60.0 %)** — trophies **2720 → 3000 (crop-verified `3000`, conf 1.0)**.
  **GOAL REACHED — 3000 trophies on 2027-01-01 17:28.** Loop stopped at the target; no further block
  launched (to avoid risking a drop below 3000).
  - Final state: 3000 trophies · gold 281,531 · gems 1,115 · CL 230 · pass 15/20 crowns · clan POWER
    AUTISM · deck spear-giant (v7.28).
  - Session tally (blocks 21–30 after the adb 35.0.2 fix + Dec 31 client update): **154W–145L (51.5 %,
    n=299)**, 2601 → 3000 with the client's post-update reward inflation (trophy swings −108 … +215).
  - Infra: adb platform-tools 35.0.2 server, zero crashes across ~11 h; `tools/upgrade_deck.py` and the
    shop scans documented above.

### 2027-01-01 17:40–19:40 — claim sweep + card upgrades at 3000 (user: "claim rewards and upgrade cards")

- **皇室通行券 Lucky Loop claimed** (tier 90 幸運循環): chest → 萬箭齊發 ×? (1420/4, "可以升級了!"), gold
  281,531 → **281,931**; pass 15/20 crowns; Lucky Loop now drained.
- **卡牌收藏等級 (CL) trajectory**: 230 → **261** by upgrading cards (each card level = +1 CL; panel says
  `卡牌升級：+1`). Claimed **CL 250 → 寶石 ×60** (gems 1,115 → 1,175), **CL 260 → 寶石 ×60** (→ **1,235**)
  **+ 哥布林大隊 普通卡 ×900 已解鎖 → 416/2 可以升級**.
- **Card upgrades done**: ~31 level-ups through 收藏 → tile → 升級 (tile button y≈409 per row) → panel
  升級 → 確認; costs are the classic low-level steps (5 / 20 / 50 / 100 / 200 gold). Gold spent **5,420**
  (281,931 → **276,111**). Cards upgraded include 炸彈兵 (→3級), 野蠻人, 野豬騎士, 哥布林大隊, and ~25 more
  commons (3級-7級). Deck cards (Goblins/Archers/Minions/Spear Goblins/Fireball/Giant/Mini P.E.K.K.A/
  Musketeer) were **NOT** upgradeable — their copies counters (406/1000, 0/800, 0/1000, 0/200, 4/200) are
  short, and the 升級 tap raises `您需要1000張卡牌才能升級！` (no gold-buy-missing-copies option appeared).
- **No gold card shop** re-confirmed (商店 = HK$ bundles only); the gold spend went to 升級, not card purchase.
- **Daily puzzle** (活動 → 每日謎題, 超困難, 待解決 7): `挑戰次數：0` → cannot start.
- 3000 trophies milestone: lobby bubble opens **10階競技場 野豬山** preview (unlocks at 3000) — no claim.
- Final lobby state after sweep: **3000 trophies · gold 276,111 · gems 1,235 · CL 261 · pass 15/20 ·
  clan POWER AUTISM**. No runner running (loop stopped at target).

### 2027-01-01 22:00–22:40 — new loop: 5000 target; bracket measured; deck-switch priced

- **New /loop goal: 5000 trophies.** `docs/PLAN-5000.md` (rate math: +2000 needs ~45–67 net wins; the
  2601–3000 rate was 51.5 % with ~+44/net-win; the only lever is card strength).
- **Block 31 (v7.28 at 3000) — 2W–7L (22 %, 9 results) + 1 abandoned = the 3000 bracket is much harder.**
  Killed the runner at 22:31, waited out the forfeited match, dismissed → lobby still **3000** →
  **trophy floor at the 10階競技場 entry protects 3000** (cannot fall below once reached). Ladder at 3000
  is risk-free from here on.
- `docs/DECK-SWITCH-5000.md` (point 3): best meta overlaps — **2.6 Hog cycle 6/8** (missing **Log,
  IceSpirit**; meta version needs 進化 Cannon/evolving Skeletons/英雄 Musketeer) and **Mortar bait 6/8**
  (missing SkeletonBarrel, BarbarianBarrel); no meta deck in the 358 shares ≥7 cards.
- Point 2 (in progress): clan request at **10階競技場 now grants 40 common / 4 rare per request** (was 30/3
  at 9階). Request-grid Giant tile still unfound by OCR/vision (vision said row3-col3 = Archers when
  tapped) — the finder needs pixel matching; noted that the grid's `7級 3263/200` tile is *not* Giant
  (Giant is 0/200).
- Block 32 launched 22:37 (v7.28, 30 matches, log `2027-01-01-ladder-run11.out`).

### 2027-01-02 00:30 — block 32 done; event + Lucky Loop claims; ladder paused at the 3000 gate

- **Block 32 (v7.28 at 3000, 22:37→00:24): 12W–17L (41.4 %, 29 results)** — trophies 3000 → **3030 (+30)**.
  Blocks 31+32 at 3000: **14W–24L (36.8 %, n=38)** → below the 45 % gate → **ladder paused** (no block 33).
- Claims: **節日大作戰 → 神秘聖誕老人 scene 1/4** → 4 gold claims (+1809, +3080, +3387, +3244) →
  gold 281,311 → **292,831 (+11,520)**; 超級大獎 29/36 (`已領取`).
  **Lucky Loop (20/20 crowns) claimed** → **獵人 Hunter 史詩卡 已解鎖** (6級 2/2).
- **CL 261 → 267** (Hunter unlock/levels); gems 1,235 unchanged.
- Giant request scan re-run (3 sweeps, ~13 names seen, 0 hits): the grid did not scroll on swipe and no `巨`
  token ever appeared → request not submitted; the finder problem is unchanged.
- State: **3030 trophies · gold 292,831 · gems 1,235 · CL 267 · pass 20/20 · clan POWER AUTISM**; no runner.

### 2027-01-02 00:45–01:10 — request flow re-check: an accidental request is already pending (cooldown 6h51m)

- Ladder stays paused (3000-bracket 36.8 % over 38).
- 社交 → 聊天 shows: `正在請求捐贈！ · 您有 389/100 · 捐贈 · 收到卡牌 0/40 · 6小時51分鐘`
  → **a request is already pending** — the scan sweeps at 00:30 accidentally submitted one (a **common ×40**
  request; 10階 budget is 40 common). Cooldown ends ~07:20.
- Tapping `請求卡牌` raises the re-request dialog: `再次請求需等待6小時52分鐘… 注意：當前已發布的捐贈請求將被移除！`
  → costs **42 gems**; declined (closed with the red X at 698,446).
- Navigation note: in the deck/social tab layout the bottom nav differs (社交 icon at ~715,1265 with a green
  dot; tapping the already-selected 社交 label at 655,1319 re-opens the deck editor). Reach the clan page by
  tapping the 社交 **icon** (715,1265), then 聊天 (612,304) → 請求卡牌 (144,1137).
- Deck intact (牌組 → 出戰牌組 still the 8 spear-giant cards, 9級/10級, counters unchanged: 1406/1000 etc.).
- State: 3030 trophies · gold 292,831 · gems 1,235 · CL 267; no runner.

### 2027-01-02 00:50–01:00 — CL 267 → 291 via card level-ups; CL rewards to wildcards/gems; King-Tower lever found

- 24 more card level-ups through 收藏 (炸彈兵… commons, ~5–200 gold each): **gold 292,831 → 287,931** (~−4,900).
- **CL 267 → 291.** Claims: **CL 270 → 普通魔法外卡 ×20 (567 → 587/800)**, **CL 280 → 寶石 ×60
  (1,235 → 1,295)**, **CL 290 → 普通魔法外卡 ×20 (587 → 607/800)**. Next milestone 300 (+9 CL) — 60 reward.
- **King Tower screen (國王塔, from 卡牌 tab): 國王塔 10級 · `10級卡牌 3/10` · text `將卡牌升至10級或更高等級，
  以提升你的國王塔等級`.** → confirms the `已提升` mechanic = cards are boosted to the King-Tower level; to get
  the deck boosted to **11級** the account needs **10 cards at ≥10級 base** (currently 3/10). This is the
  progression lever beyond single-card copies.
- State: 3030 trophies · gold 287,931 · gems 1,295 · CL 291 · common wildcards 607/800 · rare 95/200 ·
  pass 20/20 · no runner. Request cooldown still ~07:20 (pending common ×40).

### 2027-01-02 01:00–01:05 — can wildcards fill the deck card's missing copies? Test says NO via 升級

- 收藏 → 弓箭手 tile (406/1000) → selection gives only `資訊` / `使用` (no `升級` button — the tile only
  offers 升級 when copies alone cover the need).
- `資訊` panel → `升級` (15,000 gold) tap → toast **`您需要1000張卡牌才能升級！`** — the **607 common
  wildcards are not auto-applied**. `使用` (638,1158) just re-opens the card tile.
- So with this client, 魔法外卡 (`庫存 607/800`) cannot top up a deck card's missing copies from the
  upgrade button; the wildcard-spend flow (if any) is elsewhere. Not found this iteration.
- State unchanged: 3030 trophies · gold 287,931 · gems 1,295 · CL 291 · no runner · request cooldown ~07:20.

### 2027-01-02 01:10–01:15 — CL 291 → 308 (17 level-ups, gold −29,905); CL 300/310 claimed (骷髏氣球 ×1200)

- More 收藏 upgrades (including one 10級 tile — ~15,000 gold): **CL 291 → 308**, **gold 287,931 → 258,026**
  (−29,905), gems 1,295.
- **CL milestone claims**: CL 300/310 → **骷髏氣球 普通卡 ×1200 已解鎖** (1級, 555/2 → upgradeable).
  (Panel lists 310 as top visible milestone, all `已領取`.)
- Wildcard spend UI still not found (card panel only `資訊` / `使用`; no wildcard button).
- State: 3030 trophies · gold 258,026 · gems 1,295 · CL 308 · no runner · request cooldown ~07:20.

### 2027-01-02 01:15–01:20 — claims exhausted; shop re-checked; clan chat: pending request partially filled (5/20), donation given

- CL panel: CL 308, all milestones to 310 `已領取` (nothing left to claim).
- 商店 opened via the gold `+` icon → creator-code info panel (`支持內容創作者 / 輸入代碼`); no gold-card offers
  anywhere (confirmed again).
- Clan chat (社交 → 部落戰/聊天): a clanmate (AM) had an open request with `捐贈` (您有 389/100); tapped 捐贈 →
  **gold +5** (258,026 → 258,031) — donation went through (game pays gold for donating).
- Our own pending request now reads `收到卡牌 5/20` (partially filled from 0).
- State: 3030 trophies · gold 258,031 · gems 1,295 · CL 308 · pass 20/20 · no runner · request cooldown
  ~07:20.

### 2027-01-02 01:20–01:35 — CL 308 → 324 (16 level-ups); CL 310/320 wildcard claims; ladder resumed (block 33)

- CL push: 16 more level-ups → **CL 308 → 324**, **gold 258,031 → 241,216** (−16,815).
- **CL 310 → 普通魔法外卡 ×20 (607 → 627/800)**; **CL 320 → 稀有魔法外卡 ×10 (95 → 105/200)**.
  Next milestones 330 / 340 / 350 / 360.
- **Ladder resumed** — because the 10階競技場 floor protects 3000, blocks are risk-free (losses only
  return to the floor; wins push up). **Block 33 launched 01:34** (v7.28, 30 matches,
  `2027-01-02-ladder-run1.out`, runner 45587). Waiter proc_6ecd3452314e.
- State: 3030 trophies · gold 241,216 · gems 1,295 · CL 324 · common wc 627/800 · rare wc 105/200 ·
  request cooldown ~07:20.

### 2027-01-02 03:15 — block 33: 7W–22L (24.1 %) at 3000; bracket rate 31.3 % over 67 → ladder paused again

- **Block 33 (v7.28, 01:34→03:15): 7W–22L (24.1 %, 29 results)** — ladder 3030 → **3000** (floor held).
- **3000-bracket measured rate now: blocks 31–33 = 21W–46L (31.3 %, n=67)** — the floor protects the milestone
  but the climb is impossible at this win rate → **ladder paused** again (no block 34).
- State: 3000 trophies · gold 242,816 · gems 1,295 · CL 324 · common wc 627/800 · rare wc 105/200 ·
  request cooldown ~07:20 · no runner.

### 2027-01-02 03:20–03:40 — CL 324 → 358 (34 level-ups); CL 330/340/350 claims

- CL push: **CL 324 → 358** (+34 card level-ups), gold **242,816 → 207,396** (−35,420), gems 1,365.
- Claims: **CL 330 → 普通魔法外卡 ×20 (627 → 647/800)**; **CL 340 → 寶石 ×70 (1,295 → 1,365)**;
  **CL 350 → 皇家巨人 Royal Giant 普通卡 ×1500 已解鎖** (390/2 可以升級).
- The pool of upgrade-ready tiles is thinning: one pass found only 1 tile; after resetting scroll to top
  another 8 existed → keep re-scanning from the top each round.
- Next milestone CL 360 (2 CL away).
- State: 3000 trophies · gold 207,396 · gems 1,365 · CL 358 · common wc 647/800 · rare wc 105/200 ·
  no runner · request cooldown ~07:20.

### 2027-01-02 03:40–03:50 — CL 358 → 375; CL 360 (wc ×20) + CL 370 (飛龍寶寶 進化解鎖)

- CL push: 收藏 level-ups → **CL 358 → 375**, gold **207,396 → 197,891** (−9,505).
- Claims: **CL 360 → 普通魔法外卡 ×20 (647 → 667/800)**; **CL 370 → 進化解鎖：飛龍寶寶 (Baby Dragon)
  進化 (進化碎片 6/6)** — an evolution unlocked via the CL track.
- Next milestones: 380 / 390 (80) / 400 / 410 (20). Locked cards in 收藏 read 解鎖於 15階競技場.
- State: 3000 trophies · gold 197,891 · gems 1,365 · CL 375 · common wc 667/800 · rare wc 105/200 ·
  no runner · request cooldown ~07:20.

### 2027-01-02 03:50–04:05 — CL 375 → 393; CL 380 (wc ×20) + CL 390 (gems ×80)

- CL push: **CL 375 → 393**, gold **197,891 → 170,721** (−27,170), gems 1,365 → **1,445**.
- Claims: **CL 380 → 普通魔法外卡 ×20 (667 → 687/800)**; **CL 390 → 寶石 ×80**.
- The upgrade-ready pool is depleting: several passes returned 0 tiles until the grid was scrolled back to
  the top (one pass found 7, another 6, another 5).
- Next milestones: 400 / 410 (20).
- State: 3000 trophies · gold 170,721 · gems 1,445 · CL 393 · common wc 687/800 · rare wc 105/200 ·
  no runner · request cooldown ~07:20.

### 2027-01-02 04:05–04:25 — CL 393 → 398; upgrade-ready pool exhausted

- CL push: **CL 393 → 398** (+5), gold **170,721 → 159,321** (−11,400), gems 1,445 unchanged.
- The upgrade-ready tile pool is now exhausted: five top-scrolled passes found 1, 2, 1, 1, then **0** tiles
  with an 升級 button. CL 398 = 2 short of the 400 milestone.
- Further CL needs new copies/levels → the 07:20 clan-request window is the next source.
- State: 3000 trophies · gold 159,321 · gems 1,445 · CL 398 · common wc 687/800 · rare wc 105/200 ·
  no runner · request cooldown ~07:20.

### 2027-01-02 04:30–04:40 — Giant tile-finder: offline art matching fails; a possible paging arrow exists

- Tested art-template matching on the saved request-grid screenshot (`/tmp/grid.png`, 22:37): the tile we KNOW
  is 弓箭手 (row3 col4, 406/1000) scores highest against `giant.png` (0.48) — i.e. the matcher is wrong,
  not usable. (Simple normalized-correlation on resized crops is defeated by tile frames/backgrounds.)
- Vision on the grid's bottom strip reports a small left-pointing triangle arrow at about (545, 1285) in
  the grid's bottom bar → **possible grid paging/arrow control** (untested; the grid needs an open
  request, cooldown ends ~07:20).
- Saved timer `proc_f69f6879f115` will ping at 07:20; at that boundary: open the grid, look for paging
  arrows/dots, and retry finding 巨人 (strip OCR after selecting a tile — the strip DOES print the name:
  it printed 弓箭手 when we tapped that tile).

### 2027-01-02 04:45–05:05 — paid 19 gems to re-request early; accidental submit again (骷髏兵 ×40, cooldown ~11:35)

- Chat gift banner (`來自部落成員免費禮物！ 獲得皇室通行券！ 領取 1100`) — tapping 領取 opens the
  皇室通行券 promo (`已購買！`), not a claimable gold gift.
- 請求卡牌 with 6h52m cooldown left → dialog offered the instant re-request for **19 gems** (price shrinks
  with remaining cooldown). Paid it → grid opened.
- The tile-scan (tile → detail panel with 資訊; 2nd tap closes back to chat) **accidentally submitted a
  request**: chat now shows `收到卡牌 0/40`, cooldown `6小時58分鐘`, 您有 94/400 → the requested card is the
  common tile 骷髏兵 (8級, 94/400). **Not Giant.**
- Lesson for the finder: tapping a tile opens its detail panel (`資訊`); scanning further taps drift into
  promo banners/chat. The scan needs: tap tile → read the panel's name → BACK to grid → verify
  `選擇您想要卡牌` before the next tap.
- State: 3000 trophies · gold 159,321 · gems **1,426** (1,445 − 19) · CL 398 · common wc 687/800 ·
  request cooldown ~11:35.

### 2027-01-02 05:10 — check: gift actually paid out (+1,100 gold), nothing else claimable

- Lobby: gold **159,321 → 160,421 (+1,100)** — the clan gift banner's 領取 (1100 gold) did land after the
  promo-panel detour. gems 1,426, CL 398, trophies 3000. No greens on the lobby.
- Still waiting: request cooldown ~11:35 (骷髏兵 ×40 pending); Lucky Loop reset ~17:00; ladder paused (31.3 %).

### 2027-01-02 04:40–04:50 — idle check: CL panel rule text confirmed; collection 48/124; deck unchanged

- CL panel (`卡牌收藏等級 398`, milestones 400/410 `已領取`): rule text `提升你的收藏等級！ 卡牌升級：+1
  解鎖勇者和進化卡牌：+5`.
- 收藏 header: `收藏 48/124`, chips `已提升 2 / 5`. 出戰牌組 unchanged (9級/10級 mix, counters as before).
- Nothing claimable; request cooldown ~11:35 (timer pid 73889 armed); ladder paused (31.3 %).

### 2027-01-02 07:25–09:10 — block 34 (user asked "play now"): 9W–19L (32.1 %); lobby 3011; daily claim check clean

- **Block 34 (v7.28, 07:25→09:02): 9W–19L (32.1 %, 28 results)** — lobby read **3011** after the block.
- **3000-bracket pooled (blocks 31–34): 30W–65L (31.6 %, n=95)** — still the same wall; floor holds.
- 08:01 `cra-daily-upgrade` cron skipped correctly ("tablet busy, device untouched").
- After the block: result dismissed → 節日大作戰 超級大獎 30/36 still `已領取！`; `tools/claim_rewards.py`
  → **"claimed: nothing new"** (events panel did not open ×3 → skipped).
- **No gold-for-card shop** (商店 = creator-code panel); gold spent only on 升級: 292,831 → 160,421.
- State: 3011 trophies · gold 160,421 · gems 1,426 · CL 398 · common wc 687/800 · rare 105/200 ·
  request cooldown ~11:52 · no runner.
