# TEAM-3000 — merged plan: 2317 → 3000 trophies

**Date:** 2026-12-29 · **State:** 2317 trophies, CL 219, gold 241,146, gems 915, rare wildcards 95/200,
common 347/800, deck avg elixir 3.4 (six 9級, two 10級), clan `無部落`.
**Sources:** `docs/TEAM-3000-strategy.md`, `docs/TEAM-3000-deck.md`, `docs/TEAM-3000-data.md`,
`docs/TEAM-3000-ops.md` (four parallel subagent reviews, 2026-12-29).

## Verdict

3000 is **conditionally reachable**: it needs a sustained **≥55 %** win rate over ≥500 matches.
At today's 50.3 % (89W–88L, n=177, CI 43.0–57.6) the expected drift is +0.17 trophies/match and the
walk only touches 3000 by variance (4,030 matches expected; 46.7 % hit probability in 1,000
matches). At 55 % it is ~228 matches; at 60 % ~114. **The binding constraint is not gold and not a
tweakable policy constant — it is card levels and the half of the deck's matches lost in <120 s.**

## The four findings

1. **Policy is at its ceiling.** Every decision feature is identical in wins and losses
   (deploys/min 10.21 vs 10.29, DEFEND:deploy 0.499 vs 0.506, ≥2-threat share 0.188 vs 0.188).
   The only separator is *time*: matches ending <120 s are **5W–32L (13.5 %)** vs ≥120 s
   **65W–39L (62.5 %)**; first tower lost at median 29.3 s in losses vs 42.5 s in wins; Fireball is
   **0 of 5,506** actions (the deck plays 7 of 8 cards); post-5 s elixir median 4.46 with e≥8 in only
   12/5,506 frames.
2. **Deck is right, levels are wrong.** No swap: every alternative card is level 1–3, and the deck
   overlaps 0 of 358 meta decks (every winning meta deck runs evolutions/heroes this account does
   not own). Copy gap to the next level: **4,194 copies / 78,000 gold** (3,752 after wildcards —
   rare 705, common 3,047). **No deck card is copy-ready today** (closest: Archers 206/1000, 794
   short — corrected from the subagent's 1,206 misread of the `↑` icon). Wildcards (95 rare / 347
   common) complete nothing; hold them.
3. **Free-copy levers are small and slow.** Clan requests are blocked (`無部落`) — joining a clan is
   the largest free lever (~12 rare + ~120 common copies/day → ~59 days for the rare shortfall).
   Pass drain (~100 rare wildcards), Lucky Loop (~1 chest/day), 榮耀之路 milestones (one-time),
   CL every 10 levels (~20 wildcards), shop free pack. Realistic: ~40–70 common + few rare/day now.
4. **Ops are fine but the guardrails bite.** `pgrep -f 'autoplay --deck'` misses runners launched as
   `--mode ladder --deck`; the nightly rewards cron logs "NOT in the lobby"; a stray lobby tap can
   start a `選卡對戰` draft match (recovery: force-stop ×2 + ~100 s + relaunch). Claim sweeps must
   not run during a live block. 6 blocks/30 matches ≈ 11 h at the observed cadence.

## What to do, in order

| # | Action | Why | Gate / kill |
|---|---|---|---|
| **1** | Run the **`defend_nearest_first`** arm: lane key at `engine.py:448` from `max(sum(w) per lane)` to the nearest threat's lane | 19.2 % of 2,283 DEFEND decisions see ≥2 threats and 67.9 % target x<400; wrong-lane modal agreement measured 37.1 % (36/97) — fixing lane choice can convert ~9 of the 32 sub-120 s losses → 98/177 = 55.4 % | 60-match telemetry; modal-lane agreement must beat 37.1 % by ≥10 pp, else stop |
| **2** | Gate the **w=18 left-lane bar class** (35.4 % of all DEFEND decisions, 4.56/match, same share in W and L) after a phantom-vs-real frame audit | Old x≈677 phantom is now 1.0 % (dead). Zero expected win effect — run for cost/positioning only | Frame audit first; if it burns elixir with no damage change, drop |
| **3** | **Deck Fireball** is 0 of 5,506 actions — confirm whether the card is being cycled at all; if not, the deck is playing 7 cards and one slot is dead weight | Fireball is the deck's only spell and P2 on the pick ladder | Grep a fresh block for Fireball plays; if ≥1/match, leave alone |
| **4** | **Join a clan** (user decision — the account is `無部落`) and request **Giant** every 7 h | Only lever that moves rare copies (~12/day; 59 days for the 705 rare gap) | Do not do inside a claim sweep; it is a user choice |
| **5** | Keep claiming: 榮耀之路 now at **2317** (2300 crossed → next `領取獎勵` bubble), pass free column, Lucky Loop, CL 220 milestone | CL 219 → 220 is ~1 claim pass away; each CL milestone ≈ 20 wildcards | Claim at block boundaries only |
| **6** | **Block cadence:** continue 30-match v7.28.0 blocks (or arm 1 once code lands), 6 blocks/day | 55 % needs ~228 matches = 8 blocks | Stop/go: stop if net ≤ −30 over last 60, cumulative < +50 at 4 blocks, < +150 at 12 blocks, trophies < 2200, or <45 % window |

**Do NOT retry** (measured nulls, 11 items): cycle/elixir gates, defer-push (v7.30–v7.32), defence-only,
uniform placement-depth shifts, archetype adaptation, spells (needs e≥8), x≈677 bar class, rush,
layered defence (w≥40 = 1.4 %), one-crown hold, opening-window tuning.

## Numbers to hold yourself to

- Any strategy change: **≥55 % over ≥500 matches** (275W–225L, Wilson LB 50.6 %) — a 30-match block
  cannot resolve +5 pp (needs ≈1,774 matches/arm; 30-match CI half-width ≈ ±7 pp).
- Mechanism target: **zero-crown losses from 37.5 % of losses → ≤25 %**, and <120 s blowouts
  21.6 % → ≤15 %.
- Trophy: ±30 per match → **+683 = +23 net wins**.

## Entry points changed today (corrections to the skill/docs)

- 榮耀之路 is reached by the **lobby `領取獎勵` bubble**, not 遊戲模式 → 榮耀之路; the milestone list
  opens on the arena header and its claim buttons read `收集` / `選擇` / `領取`, unlocking
  sequentially per claim (verified 2026-12-29).
- Lobby claim sweep can hit the `選卡對戰` draft: a stray tap on the lobby/bottom nav started a
  draft match that cost two force-stops; no bot was running.
