# TEAM-3000 — review of the v7.28 decision policy and the experiment ladder to ~55%

Date: 2026-12-29. Scope: read-only review of `autoplay/strategy.py`, `autoplay/engine.py`,
`docs/RESULT-v730.md`, `docs/RESULT-v732.md`, `docs/STRATEGY-REVIEW-v727.md`,
`docs/BLOCK-45-corpus-policy-fit.md`, `docs/DAILY-CYCLE.md`, `docs/UPGRADE-PLAN.md`, `README.md`,
and the 177 read matches in `~/.hermes/cra/daily/2026-12-29-ladder-run{1..6}.out`
(and `2026-12-29.json`). No device, adb state, code, log or strategy entry was touched; this file is
the only write. All arithmetic below was run in Python over the six `.out` files and the `summary:`
tables they end with; where a number is quoted from a doc it is cited with its file.

Ladder state: 2,317 trophies (target 3,000), collection level 219, deck `spear-giant`
(Goblins · Archers · Minions · Spear Goblins · Fireball · Giant · Mini P.E.K.K.A · Musketeer,
avg 3.4), cards 9–10, gold 241,146, gems 915, rare wildcards 95/200, common wildcards 347/800.

---

## 0. Headline

- **v7.28.0 (defence-reserve) over 177 result-bearing matches today: 89W–88L = 50.3 %,
  Wilson 95 % CI 43.0–57.6 %.** That is the best sustained record in the repo's history at
  n≥100 (v7.28's earlier cohort was 43.4 %, n=452, CI 38.9–48.0; v7.27 42.7 %; v7.29 40.5 %;
  v7.30 pooled 45.6 % — `docs/RESULT-v730.md`). Six blocks of the same config:
  16–13 (55.2 %), 15–15, 16–14, 11–19 (36.7 %), 14–14, 17–13 (56.7 %).
  Blocks of one unchanged config already span **20 pp**, so a 30-match block cannot
  separate a real +5 pp change from noise. `2026-12-29.json` describes only the last block
  (30 matches, 17W–13L, 56.7 %, deploys_mean 30.6, defends_mean 10.7).
- **The policy plays the same game in wins and losses.** Every decision-level feature I could
  measure is within 1 pp: deploys/min 10.21 vs 10.29, defends/min 5.24 vs 5.17, DEFEND-per-deploy
  0.499 vs 0.506, share of DEFEND decisions that see ≥2 threats 0.188 vs 0.188, left-lane share
  0.701 vs 0.704, mean DEFEND cost 2.463 vs 2.508, tank-answered-with-<4-elixir 0.446 vs 0.442.
  The **only** state that differs is the phase: in losses **51.7 %** of a match's DEFEND decisions
  fall in the first 60 s, vs **39.7 %** in wins.
- **Match length is the discriminator.** Of the 141 matches with a logged duration, those ending
  **before 120 s are 5W–32L (13.5 %, CI 5.9–28.0, n=37)**; those **≥120 s are 65W–39L
  (62.5 %, CI 52.9–71.2, n=104)** — non-overlapping intervals. 36 matches have no duration line
  (19W–17L).
- Arithmetic for the target: 55 % of 177 = 98 wins, i.e. **+9 net wins**. Converting 9 of the 32
  sub-120 s losses to wins gives 98W–79L = 55.4 %; converting them at the ≥120 s rate (62.5 %)
  gives 107W–70L = 60.5 %. Standing at 50.3 %, detecting a real +5 pp needs **≈1,774 matches per
  arm** (80 % power, two-sided α=.05); the pre-registered gate used in `RESULT-v730.md`
  ("≥55 % with Wilson LB > 48 % over two consecutive 30-match blocks") is **unsatisfiable at
  55 %** — a 17/30 block has LB 39.2; LB>48 needs ≥20/30 (66.7 %). Gate the next arms on the
  mechanism metrics first (lane agreement, x-share, first-tower-lost time), win rate second.
- Recommendation in one line: **the next two arms must change defence state-selection (lane by
  nearest threat; the w=18 left-lane bar class), not the elixir/cycle thresholds or the push —
  every entry in the (d) list of §4 is already measured null.**

---

## 1. What each registry version actually changes (one paragraph each, from code + docs)

### v7.28.0 — `defence-reserve` (`autoplay/strategy.py:1715-1721`)
Clones **v7.23** (not v7.27) and changes one field, `cycle_min_elixir` 0.0 → 4.0: the bot stops
spending its bar on cheap cycles (`cycle_at` stays 3.0) so a DEFEND is affordable when a push is
inbound. It therefore does **not** carry v7.27's forward defence geometry: its `defend_y_min` 780,
`defend_intercept_dy` +50 and `defend_front_offset` +20 are v7.23's, so defenders still land
*behind* the threat (today's median DEFEND target y = 957, i.e. behind the tower bar at ~838).
Measured record before today: 452 matches 43.4 % (CI 38.9–48.0, `RESULT-v730.md`), last 85 rows
32W–53L (37.6 %, `STRATEGY-REVIEW-v727.md`). Today at 1,937→2,317: 89W–88L (50.3 %).

### v7.29.0 — `cycle-at-eight` (`strategy.py:1736-1743`, doc `RESULT-v729` via `STRATEGY-REVIEW-v727.md`)
Clones **v7.27** and changes only `cycle_at` 3.0 → 8.0, so the 4 s win-condition hold that starts
at 6.5 elixir is entered at 8.0 and reaches the 9.0 Giant gate in 2.8 s at 1x; the opening window
is unchanged. Measured 85W–125L (40.5 %, n=210, CI 34.1–47.2); CYCLE fell 8.1→1.6 per match and
DEFEND rose to 18.4, but 65 of 66 PUSHes were opening PUSHes and only one came after 25 s
(125.4 s, under 2x elixir); rolled back to v7.28. It is the arm that closed the pure elixir-gate
family.

### v7.30.0 — `defer-minor-defence` (`strategy.py:1757-1764`, doc `RESULT-v730.md`)
Clones **v7.28** and adds one boolean `defer_defence_for_push=True`: when Giant is playable in
hand and exactly one minor threat exists (total bar width below `minor_threat_width` 45), the
bot returns None and banks instead of DEFEND, then fires the normal supported 9-elixir PUSH
before DEFEND. Major threats (danger ≥45), two or more threats, no Giant, or an unready/unaffordable
Giant still go to DEFEND. Measured 15W–15L in run11 plus 11W–16L in run12 = **26W–31L (45.6 %,
n=57)**; the deferral fired only in the opening (3 events at t=1.9–2.1 s, elixir 9.87–9.93) and
produced **zero** PUSHes after 25 s, although 29 logged mid-game DEFEND states had e≥5 (195 had
one threat with w<45). The diagnosed cause is the `sure` filter (`engine.py:227-230`) removing an
ambiguous Giant whenever another card is confident. Family verdict in that doc: no further
`cycle_at` / `cycle_min_elixir` / Giant / wincon / ATTACK-FLOOR knob should be promoted.

### v7.31.0 — `defer-ambiguous-giant` (`strategy.py:1775-1782`, `RESULT-v730.md` §"Next Arm", `RESULT-v732.md`)
Clones v7.30 and adds one boolean `defer_accepts_ambiguous_wincon=True`: the defer branch looks up
the win condition in `available_hand` (the pre-`sure` ready+affordable hand, saved at
`engine.py:210`) instead of the certainty-filtered `hand` at `engine.py:387`, so a low-margin but
affordable Giant can start the deferral. All other branches and the major/multi-threat gates are
unchanged; the defensive card selection is still on the confident hand. **Registered and tested
(`tests/test_defer_ambiguous_v731.py`) but never run on the ladder** (no ladder record exists in
`docs/`). Its known weakness: no persistence across a transient threat.

### v7.32.0 — `defer-until-push` (`strategy.py:1792-1799`, doc `RESULT-v732.md`)
Clones v7.31 and adds one numeric field `defer_hold_budget=14.0`, backed by a module-level
per-match latch `_DEFER_BANK` (`engine.py:10`, reset on clock rollback at `engine.py:837`, logic
`engine.py:375-428`). The first eligible minor-threat state starts a 14 s latch that keeps
returning None even if the threat disappears (so SUPPORT/CYCLE cannot eat the bank), and emits the
normal supported PUSH once elixir reaches 9.0; a major threat, two threats, loss of the Giant or
the timeout cancels it and ordinary DEFEND resumes. Fourteen seconds covers the 10.6–11.2 s
needed to go 5.0–5.2 → 9.0 at 1x with 2.8–3.4 s margin. Pre-registered gate: ≥1 logged
`PUSH Giant after deferring minor defence` at t>25 s within the first 10 matches, else stop.
**Registered only, never run on the ladder.**

---

## 2. Diagnosis of the dominant failure modes (today's logs)

All numbers: 177 result-bearing matches, `2026-12-29-ladder-run{1..6}.out` (run1 29 results,
run2/3/4/6 30, run5 28; 3 headers with no RESULT dropped). Decision lines counted with
`t=\s*([\d.]+)s (DEFEND(?:-AIR)?|OPENING CYCLE|CYCLE|COMBO|SUPPORT|PUSH)\b` — 5,506 actions:
CYCLE 2,309 · DEFEND 2,283 · OPENING CYCLE 455 · COMBO 223 · SUPPORT 154 · PUSH 82.

### 2.1 Crown shape: the "zero-crown loss vs 3-crown win" story is only half true now
Joint (crowns ours, crowns theirs), from the `summary:` gold-pixel lines (≈4.6k px = 1 crown,
9.6–10.2k = 2, 14.1–15.3k = 3, 0 = none):

| | ours 0 | ours 1 | ours 2 | ours 3 | total |
|---|---:|---:|---:|---:|---:|
| **wins** | 0 | 11 | 8 | 70 | 89 |
| **losses** | 33 | 53 | 2 | 0 | 88 |

- Wins are big: **70/89 = 78.7 % are 3-crown**; 68/89 concede ≤1 crown.
- Losses are **not** mostly zero-crown: **53/88 = 60.2 % took exactly one tower**; 33/88 = 37.5 %
  are zero-crown. 42/88 (47.7 %) conceded three crowns, 32 two.
- So the loss mode is "lost the race after having taken a tower" (or "got 3-crowned fast"), not
  "dealt nothing". This replicates BLOCK-45's corpus finding that aggregate behaviour does not
  separate winners from losers and that winning here is usually a 1-crown hold.

### 2.2 Match length is where the win rate is decided
Duration (`match over after Ns`), 141 of 177 matches:

| bucket | W | L | win % |
|---|---:|---:|---:|
| <60 s | 2 | 13 | 13.3 |
| 60–119 s | 3 | 19 | 13.6 |
| 120–179 s | 52 | 32 | 61.9 |
| ≥180 s | 13 | 7 | 65.0 |
| no duration line | 19 | 17 | 52.8 |

- **<120 s: 5W–32L (13.5 %, CI 5.9–28.0) vs ≥120 s: 65W–39L (62.5 %, CI 52.9–71.2).**
- The 37 short matches are 26.2 % of those with a duration; the 32 short losses are 36.4 % of all
  losses. If a change only converts a third of them, the day goes 98W–79L (55.4 %).
- Per-phase tower rates (LOST/TOOK events, per match-minute of exposure): 0–60 s wins 0.70 lost /
  0.61 took, losses 0.83 / 0.57; 60–120 s wins 0.41 / 0.39, losses 0.50 / 0.24; 120–180 s wins
  0.18 / 0.38, losses 0.20 / 0.31. The bot is only *behind* in the 60–120 s window, and only in
  the sub-120 s matches.
- First tower lost: median **29.3 s** in losses (46/88 = 52.3 % before 30 s) vs 42.5 s in wins.
- All 13 losses under 60 s look identical to the population (deploys 5–9, defends 2–6, 0–1 crown,
  3 conceded) — nothing in the decision mix distinguishes them; they are 0–3 and 1–3 blowouts
  (e.g. run1 m21: LOST 24.2 s, TOOK 29.0 s, LOST 39.8 s, match over 40 s).

### 2.3 Defends vs deploys: no difference, and one structural gap
- Per match: deploys 27.1, defends 12.9 (47.6 % of deploys), attempts 31.1.
  Wins 28.9/13.9, losses 25.2/11.9 — the gap is duration, not behaviour.
- Per minute: deployments 10.21 (W) vs 10.29 (L); defends 5.24 vs 5.17; DEFEND:deploy 0.499 vs
  0.506. Cadence and defensive load are **not** the constraint (consistent with the corpus:
  8.33 vs 8.23 plays/min, BLOCK-45).
- 437/2,283 DEFEND decisions (**19.2 %**) see **≥2 threats**, yet the engine returns exactly one
  card per decision; DEFEND→DEFEND gaps are median 7.5 s (p25 3.9 s). `layered_defence` cannot
  help as shipped: it needs `w>=40` (31/2,279 decisions = 1.4 %) and `e>=7` (only 25 of 5,506
  post-5 s decisions reach e≥7; 181 reach e≥6).
- Elixir: DEFEND `elixir_before` median 4.45 (p10 3.67, p90 5.26); CYCLE median 4.48 (p10 4.45);
  OPENING CYCLE median 6.04 (p90 9.92); PUSH median 9.92. **Post-5 s decisions: median 4.46,
  e≥8 in 12 of 5,506, e≥6 in 3.5 %** — the bar is pinned at ~4.45 by `cycle_min_elixir=4.0`, so
  only one 2–3 cost card is ever affordable at the moment a threat is answered (mean DEFEND cost
  2.47).
- DEFEND card histogram: Goblins 949, Spear Goblins 517, Minions 303, Archers 261, Musketeer 125,
  Mini P.E.K.K.A 119, Giant 9. `tank`-tagged (w≥30) is 219 decisions (9.6 %), of which Goblins
  89 (40.6 %) — the tank path prefers Mini P.E.K.K.A but at 3.7–4.45 elixir the 4-cost card is
  not playable (and Minions is not always in hand).
- **Two measured state defects in defence selection:**
  1. **The w=18 bar class is 807/2,279 = 35.4 % of all DEFEND decisions**, present in 168/177
     matches (4.56/match), 641 of them at x<400. It is the single largest consumer of defenders.
     Its share is **identical in wins and losses (0.370 vs 0.370)** — it does not correlate with
     losing, so it is either a real low-HP/small unit or a phantom; the logs cannot tell.
  2. **67.9 % of DEFEND decisions (1,548/2,279) target x<400**, median per-match left share 75 %;
     the lane is chosen as `_lane_key = max(_lanes, key=sum(w))` (`engine.py:448`), so aggregate
     width beats "already at the tower", and the x≈300 w=18 class (807) biases the left lane.
     The old **x≈677** fingerprint is **1.0 % today (22/2,240)** — that specific arm is dead.

### 2.4 Opening window: not a discriminator any more
- First 20 s: deploys 4.92 (W) vs 5.01 (L); DEFEND 1.94 vs 2.00; OPENING CYCLE 2.42 vs 2.52.
  First DEFEND at mean t=9.1 s (W) vs 8.8 s (L); 43 DEFENDs happen at elixir 9.9.
- PUSH is an opening-only event: 82 PUSHes in 177 matches (0.46/match), **77 at t≤5 s** (median
  2.0 s), **5 after 25 s** (142.2, 155.6, 168.2, 191.3, 198.6 s). Win rate with an opening PUSH
  41/75 (54.7 %) vs 48/100 (49.6 %) without — Fisher p = 0.445.
- So neither the opening tempo nor the opening all-in separates the results; v7.29/v7.30 already
  established this on the older base (RESULT-v730: 12/26 vs 14/31, p=1.0).

### 2.5 Perception, actuator and dead features (so the next arm is not aimed there)
- Actuator is clean: retries 0.5/match (max 17), `gaveup` 0.01, `unknown` 0, `slot_rest`/`card_rest`
  0, elixir leaked at cap 1.7 % (W) / 2.6 % (L). Attempts 31.1 vs deploys 27.1 → ~4 per match are
  refused before the tap, `learned_floor` 4.29 (W) / 2.78 (L) — the learned per-card elixir floor
  is unmet (hand-read cost mismatch, not a tap failure).
- ONNX sensing is sparse but symmetric: 40.5 % of `[sense]` samples report enemy=0 and 73.8 %
  report ours=0; mean threats 0.45/sample. Not a lever for this report.
- **Fireball is a dead card: 0 of 5,506 actions.** CYCLE excludes spells (`engine.py:236-244`),
  `spells_enabled=False` (v7.23 inherits it), and the spell branch needs
  `e >= fireball_min_elixir` 8.0 (`engine.py:287,295`), which post-5 s decisions reach 12 times
  in 5,506. The deck therefore plays **7 of 8 cards** (playable avg elixir 3.29, not 3.375).
- `[opp] opp: unknown` in **806 of 806** logged samples, so `rush_enabled` (needs opponent elixir
  <3) can never fire.

---

## 3. Ranked experiment arms (one variable each)

Ranking: expected effect on the §0 arithmetic × cost of falsifying it. Each arm clones v7.28.0 and
changes one thing; none is bundled. Reference gate metrics, measured today: left-lane share 0.679,
≥2-threat share 0.192, w=18 share 0.354, DEFEND/min 5.2, first-tower-lost <30 s = 46/88 losses,
<120 s bucket = 5W–32L, win rate 89/177 = 50.3 %.

### Arm 1 (first): `defend_nearest_first` — pick the lane with the threat nearest our tower
- **Change.** New opt-in bool `defend_nearest_first: bool = False` on `Strategy` (next to
  `defend_only_when_tower_threatened` at `strategy.py:79`), read with `getattr` at
  `engine.py:448`; when true the lane key becomes
  `max(_lanes, key=lambda k: (max(u["y"] for u in _lanes[k]), sum(u.get("w",0) for u in _lanes[k])))`
  instead of `max(_lanes, key=lambda k: sum(u.get("w",0) ...))`. Only the lane key changes; the
  card selection and the defender target (`defend_y_min` 780 / `dy` +50) are untouched.
- **Why.** 19.2 % of DEFEND decisions have ≥2 threats; the current key lets a wide distant cluster
  outvote a unit already at the tower, and 67.9 % of all DEFEND decisions go left (median 75 %/match)
  in a lane whose single largest component is the w=18 class. The recordings audit already put
  wrong-lane modal agreement at **36/97 = 37.1 %** (decision level 74/201 = 36.8 %) on v7.27 loss
  clips (`RESULT-v730.md`, §"What is the binding constraint"); this is the same rule, untested as
  a one-field arm (the doc only proposed it).
- **Expected.** This is the only arm whose mechanism metric already exists. Converting 9 of the
  32 sub-120 s losses → **98/177 = 55.4 %**; at the ≥120 s rate it would be ~107/177 = 60.5 %. The
  realistic effect is partial: ≥2-threat states are 19.2 % of defences and only a subset are
  wrong-lane.
- **Kill.** 60-match telemetry: modal-lane agreement must rise above 37.1 % by ≥10 pp; if it does
  not move, stop before spending a win-rate sample. Also stop if DEFEND count rises >10 % without
  the first-tower-lost <30 s share falling (currently 46/88 losses). Win-rate promotion only at a
  stated sample (≈1,774 matches for +5 pp) or a sequential decision, not one 30-match block.

### Arm 2: reject the w=18 left-lane bar class (frame-audit prerequisite)
- **Prerequisite (no ladder match).** Run `Senses.read` over the dumped frames (`CRA_DUMP=1`,
  `runs/frames/`) for 3–5 matches and label every bar with w=18 at x∈[280,360]. The old x≈677
  phantom is dead (1.0 %), so this class has to be established, not assumed.
- **Change.** Opt-in bool `reject_phantom_x300_w18: bool = False` on the strategy passed into
  `Senses.read`, rejecting a raw bar only when `w == 18` (or 16–19) and `280 <= x <= 360` before
  it enters `threats` (same place as the old fingerprint rule, `senses.py` before the tower
  demotion).
- **Why.** 807/2,279 = 35.4 % of DEFEND decisions, 4.56 per match, 168/177 matches; at mean
  DEFEND cost 2.47 that is ~35 % of the defence spend. **Caveat that must be said up front:** its
  share is identical in wins and losses (0.370 vs 0.370), so the expected win-rate sign is zero;
  the reason to run it is cost/positioning (it also biases the lane key in Arm 1).
- **Kill.** If the frame audit labels it a real unit ≥95 % of the time, drop the arm before any
  live match. If phantom: 60-match telemetry requires the x∈[280,360] DEFEND share to fall ≥50 %
  with **no** rise in first-tower-lost rate; otherwise stop. Do not promote on win rate alone.

### Arm 3: `defend_only_when_tower_threatened=True` — stop answering threats still walking in
- **Change.** v7.28 clone with the existing field set True (`strategy.py:79`; `defend_threat_y`
  stays 760). `engine.py:430-437` then drops threats with `y < 760` and skips DEFEND when none
  remain.
- **Why.** Losses put 51.7 % of their DEFEND decisions in the first 60 s (wins 39.7 %) and lose
  their first tower at median 29.3 s; **v7.28's `defend_y_min` 780 and `dy` +50 place the
  defender at median y 957, behind the tower (838)**. A DEFEND fired while the threat is at
  y≈730–760 (target y<810: 173/2,283 = 7.6 %) spends the 4.45 bar before the real push arrives.
  The field is coded and never run on the ladder (campaign-only).
- **Expected.** Small and bounded: at most 7.6 % of DEFEND actions skipped at the default 760;
  the elixir is then re-spent by CYCLE at 4.45 unless the threat persists, so the upside is the
  later (better-positioned) defender, not a bank. Ranked third for cost, not for expected size.
- **Kill.** If <5 % of decisions are skipped in 10 matches the gate is inert → stop. If DEFEND
  count does not fall or the first-tower-lost <30 s share (46/88) does not fall in 60 matches → stop.

### Arm 4 (account/deck, not a Strategy field): make the 8th card playable
- **Change.** Swap the one deck slot occupied by Fireball (0/5,506 actions, §2.5) for a 1–3 cost
  card the cycle will actually play. (Enabling the spell rule instead is **two** fields —
  `spells_enabled=True` *and* `fireball_min_elixir` 8.0 → ~4.5 — because the bar never reaches 8
  after t=5 s; do not bundle it with a strategy arm.)
- **Why.** 7 of 8 cards are in the rotation; a 4-cost card is dead in hand ~half the time
  (4-card hand) and the playable deck's avg elixir is 3.29 rather than 3.375.
- **Expected.** Rotation gets one more playable card; effect on win rate likely small (the
  aggregate-play family is inert, §4). Measured signal: played-card histogram gains the new card
  at ≥0.3 plays/match.
- **Kill.** If the new card is not played ≥0.3 times/match in the first 10 matches, the swap is
  inert; if deploys/min falls >15 %, revert.

### Arm 5 (not a strategy experiment): card levels — the only remaining non-policy lever
- Today's logs replicate `DAILY-CYCLE.md`'s conclusion (two blocks, 95 matches: "wins and losses
  deploy about the same"): every decision-level statistic is within 1 pp (§0). With 241,146 gold
  and 95/200 rare + 347/800 common wildcards idle, the balance is levels, not knobs. `data/collection.json`
  is the 2026-12-19 snapshot (26/124 owned, levels 6–9, deck cards 6–9) and is stale against today's
  9–10; re-read it (`tools/read_collection.py`) before spending. This is budget for the account,
  not a change to v7.28, and it cannot be tested by a 30-match block.
- Already queued and not to be double-booked: **v7.32** (§1) has its own pre-registered 10-match
  mechanism gate. Do not bundle any arm above with it.

---

## 4. What NOT to retry (measured nulls, with the number)

1. **Any further elixir-gate knob** (`cycle_at`, `cycle_min_elixir`, `giant_min_elixir`,
   `wincon_min_elixir`, `wincon_hold_budget`): v7.29 `cycle_at` 8.0 → 85W–125L (40.5 %, n=210),
   CYCLE 8.1→1.6/match and only 1 post-opening PUSH; v7.28 `cycle_min_elixir` 4.0 is today's base;
   RESULT-v730 §1 declares the family closed. `ATTACK-FLOOR` is unreachable as a one-field change
   (needs e≥9; e≥8 occurs 12 times in 5,506 post-5 s decisions).
2. **More defer-bank / push-gate arms.** v7.30 pooled 26W–31L (45.6 %, n=57) with **0** PUSHes
   after 25 s in 57 matches; opening PUSH is not associated with winning (41/75 vs 48/100,
   p=0.445; RESULT-v730 12/26 vs 14/31, p=1.0). v7.32 is the pre-registered fix; don't stack a
   second variable on it.
3. **Defence-only / attack suppression.** `defensive_posture=True` (suppress attack while a tower
   is <75 % HP) measured 0W–5L with zero crowns in all five (skill §7o); "defending-only is a
   forfeit" on this deck. v6.2's defence+spells near-miss also spent elixir without converting.
4. **Uniform placement / depth shifts (cycle or defence).** v7.5 moved ranged cycle cards to the
   bridge: 13 deploys, 0/70 frames across the river, 0 damage, 14,691 conceded. Sim: five depth
   configurations 42.5–46.9 % (later 88.3–95.8 % after the mirror fix), all overlapping. Per-card
   corpus placements *were* shipped (v8.0) and went 1W–5L together with one-crown hold
   (BLOCK-45); the fitted tile is a weak average (modal share 0.06–0.14).
5. **Archetype adaptation.** Sim `exp6_adapt` (STATUS.md §7): 36 pp spread across five reactive
   archetypes, a 92–100 % reliable read, yet every tempo-neutral switch lost or tied (cycle 76.7 →
   62.0 vs beatdown, p≈0.006; 85.3 → 82.0 air; 62.0 → 53.3 spellbait; 93.3 → 87.3 siege); the
   oracle arm was worse than the online read (50.7 vs 62.0).
6. **`spells_enabled=True` alone.** A no-op: needs `e ≥ fireball_min_elixir` 8.0 and post-5 s
   elixir is median 4.46 (max 9.93, 12 decisions ≥8 of 5,506). Spells also already lost (v6.2,
   v7.11, v7.19; sim 81.9/76.2 vs 95.6 with conceded damage rising).
7. **The x≈677 phantom gate.** Only **22/2,240 = 1.0 %** of DEFEND decisions today (vs 489/3,237
   = 15.1 % in v7.27). The fingerprint has moved; re-running that specific coordinate is wasted.
8. **`rush_enabled`.** Opponent elixir is `unknown` in 806/806 `[opp]` samples → the gate cannot
   fire.
9. **`layered_defence=True`.** Requires w≥40 (31/2,279 = 1.4 %) and e≥7 (25 of 5,506 post-5 s
   decisions) → the branch essentially never executes.
10. **`one_crown_hold`.** v8.0 shipped it and went 1W–5L; today taking the first tower converts
    only 34/58 = 58.6 % (losing first: 54/118 = 45.8 %), and 60.2 % of losses had taken a tower.
    A one-tower lead is not a lock here.
11. **Opening-window tuning** (`opening_seconds` / `opening_margin`): first-20 s behaviour is
    identical in W and L (§2.4), and the v6.3 note already says the relaxation does not protect
    against a committed opener.

---

## 5. Reproduction

```bash
# per-run results (all v7.28.0)
grep -c 'RESULT: win' ~/.hermes/cra/daily/2026-12-29-ladder-run*.out
python3 - <<'EOF'
import re, glob
from collections import Counter
for f in sorted(glob.glob('/Users/jerryho/.hermes/cra/daily/2026-12-29-ladder-run*.out')):
    t = open(f, encoding='utf-8', errors='replace').read()
    print(f.split('/')[-1], Counter(re.findall(r'RESULT: (win|loss)', t)),
          len(re.findall(r'match over after (\d+)s', t)), 'durations')
EOF
```

The 6 blocks: run1 16–13, run2 15–15, run3 16–14, run4 11–19, run5 14–14, run6 17–13
(89W–88L; 177 result-bearing of 180 headers). `summary:` lines in each file carry the
`deploys/defends/gold ours/theirs` per match and were matched to result lines by their
`deploys=`/`defends=` signature (177/177 matched; 0 mismatches).
