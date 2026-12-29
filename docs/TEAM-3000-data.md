# Team 3000 Data — 2026-12-29 ladder

Date: 2026-12-29 (HKT) · Strategy on all six blocks: `v7.28.0 (defence-reserve)`, deck `spear-giant`
Scope: the six `2026-12-29-ladder-run{1..6}.out` logs, the one `2026-12-28-ladder-run7.out`, and
`runs/results.jsonl` (2,850 rows, latest `2026-12-24T21:02:36`). All statistics below were computed by
script from the logs; no log or live state was modified.

**Verdict: conditionally yes, not from today's evidence.** Today is **89W–88L = 50.3% [95% CI 43.0–57.6%]**
over 177 matches. That is **not** a statistically distinguishable improvement over v7.27 (88W–118L,
42.7%; Fisher p=0.151) or the archived v7.28 cohort (125W–167L, 42.8%; p=0.126). Reaching 3000 from
2317 needs **+683 = +23 net wins** at ±30. At p=0.50 the random walk hits 3000 within 1,000 matches
only **46.7%** of the time and the expected time is infinite; at p=0.55 it hits within 1,000 with
**99.8%** probability in an expected **228** matches. The bot needs to show **≥54–55% sustained over
≥500 matches**; today's 177-match sample cannot establish that.

## (a) Per-block table — 2026-12-29, all v7.28.0

`mean ends` = mean final crowns (ours/theirs) derived from the summary `gold ours/theirs` pixels
(0 if ≤500, 1 if <6,500, 2 if <11,500, else 3; ≈4,600 = 1 crown, ≈14,200 = 3 crowns). Mean duration
is the `match over after Ns` value and is the match-end time if that was meant instead. Trophy Δ is the
sum of the `trophy ±N` fields that were actually readable, with read count.

| Block (`.out`) | n | W–L | Win% [95% CI] | Mean deploys | Mean defends | Mean ends ours/theirs | Mean dur (s) | Longest W streak | Parsed trophy Δ (read/n) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| run1 | 29 | 16–13 | 55.2 [37.5–71.6] | 23.5 | 23.2 | 1.93 / 1.76 | 144.9 | 2 | +96 (13/29) |
| run2 | 30 | 15–15 | 50.0 [33.2–66.8] | 25.3 | 10.4 | 1.73 / 1.90 | 121.0 | 3 | +102 (10/30) |
| run3 | 30 | 16–14 | 53.3 [36.1–69.8] | 26.3 | 10.9 | 1.63 / 1.87 | 137.3 | 3 | +19 (10/30) |
| run4 | 30 | 11–19 | 36.7 [21.9–54.5] | 26.8 | 10.8 | 1.40 / 1.87 | 144.5 | 4 | +16 (9/30) |
| run5 | 28 | 14–14 | 50.0 [32.6–67.4] | 30.1 | 11.6 | 1.50 / 1.57 | 137.8 | 4 | −32 (7/28) |
| run6 | 30 | 17–13 | 56.7 [39.2–72.6] | 30.6 | 10.7 | 1.77 / 1.40 | 164.2 | 4 | −19 (13/30) |
| **Pooled 12-29** | **177** | **89–88** | **50.3 [43.0–57.6]** | **27.1** | **12.9** | **1.66 / 1.73** | **142.3** | **4** | **+182 (62/177)** |
| 12-28 run7 (v7.28.0) | 30 | 18–12 | 60.0 [42.3–75.4] | 20.9 | 27.6 | 1.83 / 1.70 | 153.4 | 5 | +219 (18/30) |

Two blocks are short: run1 has 29 results and run5 has 28, so the day is **177 matches, not 180**.
Files: `/Users/jerryho/.hermes/cra/daily/2026-12-29-ladder-run{1..6}.out`; the 12-28 comparison is
`/Users/jerryho/.hermes/cra/daily/2026-12-28-ladder-run7.out`. Within each file the 30-ish `RESULT:`
rows and the trailing `summary:` rows were zipped by order (they match one-for-one); they were not
summed as separate matches. run1 switches defence rate: mean defends 23.2 in run1 vs 10.4–11.6 in
runs 2–5 (12-28 run7 is 27.6), with the same printed version string — unexplained by the log.

Block-start trophy reads in the six logs: **1937 → 2094 → 2130 → 2123 → 2095 → unreadable** (run1–run6).
These do **not** reconcile with the match records: run1 16–13 (+157 on the meter), run2 15–15 (+36),
run3 16–14 (−7), run4 11–19 (−28). run6's opponent range is 2153–2300 (mean 2220), consistent with
the stated **2317**, but its own start read is missing. Treat 2317 as the user-supplied anchor and the
meter as a noisy indicator (see limits).

## (b) Pooled vs earlier blocks — is 50% real or n=177 noise?

| Cohort | Source | W–L | n | Win% | Wilson 95% CI |
|---|---|---:|---:|---:|---:|
| **2026-12-29 (all six blocks)** | run1–6 `.out` | 89–88 | 177 | **50.3** | **43.0–57.6** |
| 2026-12-28 run7 (v7.28.0) | `2026-12-28-ladder-run7.out` | 18–12 | 30 | 60.0 | 42.3–75.4 |
| 12-29 + 12-28 pooled | | 107–100 | 207 | 51.7 | 44.9–58.4 |
| v7.28 archived stable cohort | `docs/RESULT-v729.md` | 125–167 | 292 | 42.8 | 37.3–48.5 |
| v7.28 partial in `runs/results.jsonl` (Dec 24 only) | `runs/results.jsonl` | 32–53 | 85 | 37.6 | 28.1–48.3 |
| v7.27 | `runs/results.jsonl` | 88–118 | 206 | 42.7 | 36.2–49.5 |
| v7.29 | `docs/RESULT-v729.md` | 85–125 | 210 | 40.5 | 34.1–47.2 |
| v7.30 | `docs/STRATEGY-REVIEW-v727.md` | 26–31 | 57 | 45.6 | 33.4–58.4 |

Two-sided Fisher exact tests against today's 89/177: v7.27 **p=0.151**; archived v7.28 **p=0.126**;
v7.29 **p=0.065**; v7.30 **p=0.547**; 12-28 run7 **p=0.430**. Today+12-28 (107/207) vs archived v7.28
is **p=0.056**, vs v7.27 **p=0.076**. Nothing clears 0.05.

**Answer:** today's ~50% is directionally better than 42–43% but **statistically indistinguishable from
it at n=177** (the 95% CI is ±7.3 pp). The apparent 60% on 12-28 is a 30-match block whose CI is
42–75%. The block-level swing is large (run3 53.3% → run4 36.7%). This is consistent with a drift-free
~50% arm plus noise; it is not evidence of an improvement. Pooling everything readable in the new
v7.28 logs gives 107W–100L = 51.7% [44.9–58.4] over 207 matches, still overlapping the old ~43%.

## (c) Loss taxonomy (today, n=177; gold→crown thresholds above)

- **Losses n=88**: 0 crowns **33 (37.5%)**; 1 crown **53 (60.2%)**; 2 crowns **2 (2.3%)**.
- **Wins n=89**: 3 crowns **70 (78.7%)**; 2 crowns **8 (9.0%)**; 1 crown **11 (12.4%)**.
- **0-crown losses are two different failures**: 19 are **0–3** shutouts (mean **70.5 s**, 11.1 deploys,
  5.4 defends) and 13 are **0–1** long games (mean **173.5 s**, 34.7 deploys, 15.1 defends; lost on
  tower/HP at time), plus 1 at 0–2. So 0 crowns is not the same as "collapsed".
- **Opponent crowns in losses**: 3 crowns (early death) **42/88 = 47.7%**, mean **90.9 s**, 14.3 deploys,
  8.0 defends; ≤2 crowns (decided at/near time) **46/88 = 52.3%**, mean **175.7 s**, 35.2 deploys,
  15.4 defends.
- **Deploys/defends split**: wins **28.9 / 13.9**; losses **25.2 / 11.9**; 0-crown losses 22.2 / 9.6;
  1+-crown losses 27.0 / 13.3.
- **Duration**: wins mean **159.2 s** (n=70 readable); losses **125.5 s** (n=71); 0-crown losses
  **110.4 s** (n=31). 36 of 177 matches had no `match over` line.
- **Answerable vs structural**: by crowns, **55/88 (62.5%)** of losses scored ≥1 crown (answerable) vs
  **33/88 (37.5%)** zero-crown (structural). Refined: only **19/88 (21.6%)** are genuine early 0–3
  blowouts, while 13/88 (14.8%) are 0–1 time-outs. If "structural" means conceding 3 crowns, the share
  is **42/88 = 47.7%**. Raw 89W–88L = 50.3%. Zero-crown/tower-shutout losses are the clearest
  target; the 0–1 / 1–2 short-margin losses are the largest convertible pool (46 of 88 losses).

Data caveat: 6/177 gold pairs are impossible (4 wins read 3–3, 1 loss read 1–1, 1 win 1–1; e.g. win
gold ours=21104, theirs=16800), so the gold reader has occasional bad frames; crown shares above are
approximate at the few-percent level.

## (d) Explicit trophy arithmetic — reaching 3000 from 2317

Assumptions (labelled): matches are independent with constant win probability p; each win is exactly
**+30** and each loss exactly **−30**; no season reset, no arena gate, no win-streak/arena bonus, no
matchmaking feedback as trophies rise. Start 2317, target 3000 → gain **683 trophies**.
`683 / 30 = 22.77`, so the bot needs a net **+23 wins** (`+690`, to 3007); +22 net wins is 2977 < 3000.
Let net wins S_n = wins − losses; boundary is S_n ≥ 23.

**Expected matches to first hit +23 net wins**: E[T] = 23/(2p−1).
- p=0.50 → **∞** (symmetric walk, expected time infinite)
- p=0.503 (today's 89/177) → 23/0.00565 ≈ **4,030 matches** (drift 0.169 trophies/match)
- p=0.52 → 569; p=0.53 → 379; p=0.54 → 285; **p=0.55 → 228**; **p=0.60 → 114**.

**Probability of hitting 3000 within N matches** (exact absorbing random-walk DP, computed over 1,000,
3,000 and 10,000 steps; threshold +23):

| p | 1,000 matches | 3,000 matches | 10,000 matches |
|---:|---:|---:|---:|
| 0.50 | **0.467** | **0.675** | **0.818** |
| 0.55 | **0.9976** | **1.000** | **1.000** |
| 0.60 | **1.000** | **1.000** | **1.000** |

Intermediate feedback from the same DP: p=0.51 → 0.680 by 1,000; p=0.52 → 0.851; p=0.53 → 0.948;
p=0.54 → 0.987. So **p≈0.53–0.54 is where a 1,000-match attempt becomes ~95% likely to touch 3000**.

Interpretation: at exactly 50% the walk is unbiased — touching 3000 over a long horizon is more likely
than not (81.8% by 10,000) but with no expected completion time, and **no barrier keeps the account at
3000 afterwards**. A 50.3% sample is only +0.17 trophies/match of drift, i.e. ~4,000 matches under ±30.
A 55–60% arm moves the 1,000-match probability to ~1 and completion to 114–228 matches.

**Barriers/bias we can and cannot infer from these logs**
- *Resets*: none visible in the window — block-start reads run 1937→2095 and opponent trophies 1909–2300;
  no drop to an arena floor. Season reset timing cannot be inferred from one day; v7.23/v7.27 history
  (STATUS.md) shows meter reads that wander/contradict deltas. Label: no reset adjustment.
- *Win-streak / arena gates*: wins pay +30 (20 reads), +31 (7), +32 (2), +33 (1), plus **one +52 at
  streak=2**. At streak 1 the known wins average ~30.6; streak 2 includes the +52 outlier, so a bonus is
  suggested by n=1 only. No systematic streak bonus is demonstrated; treat +30 flat as the model.
- *Loss deltas*: −27 (10), −30 (7), −33 (4), −29 (3), −28 (3), −17 (1), and 2 losses read **+5** and 1
  read **+6** (impossible; meter/OCR noise). Readable wins mean **+31.2** (n=31), readable losses mean
  **−25.3** (n=31; negative-only mean **−28.6**, n=28). If losses truly cost only 28.6, a 50.3% arm
  would drift ~+1.4 trophies/match (~480 matches) rather than +0.17 — but only 62/177 deltas were
  readable and the block-start meter does not reconcile, so the task's ±30 is the defensible basis and
  the asymmetric-delta alternative is an unverified upside.
- *Matchmaking*: opponent trophies per block span 1909–2300 (run1 1909–2092, run6 2153–2300), so the
  bot is not being matched ELO-tight; p is probably not constant as trophies rise. If matchmaking gets
  harder near 3000, the fixed-p table above is optimistic.

## (e) What must change — concrete numeric targets

Current day: 89W–88L (50.3%), 177 matches. **+9 net wins** are needed just to move 177 matches from
50.3% to ≥55%: 98W–79L = 55.4% (97W–80L is 54.8%, still short). Equivalently, flip **9 of the 33
zero-crown losses (27%)** into wins (98W–79L =
55.4% over 177), or halve the **19 0–3 blowouts** to ~9 (→ ~56%). At the current 177/day volume, 500
matches ≈ 3 days; 1,000 ≈ 6 days.

Proposed **evidence thresholds** (do not promote below these):
1. **Win rate:** **≥55% over ≥500 matches (≥275W–225L, Wilson 95% lower bound ≥50.6%)**, ideally as two
   consecutive 250-match blocks pooled, with the second block not lower than the first. Today's 30-match
   blocks (CI ±15–18 pp) can never establish this; a 150-match 55% block still has LB 46.7%.
   At 54% the 1,000-match hit probability is 0.987 and expected completion 285 matches.
2. **Loss mechanism:** zero-crown losses fall from **37.5% to ≤25% of losses** (33/88 → ≤22 if losses
   stay 88) and early 0–3 blowouts from **21.6% to ≤15%**; loss mean duration rises from 125.5 s toward
   ≥135 s, and loss deploys/defends from 25.2/11.9 toward ≥28/≥13 (today's win means).
3. **Instrument:** ≥90% of `RESULT` rows carry a readable `trophy` delta (currently 62/177 = 35%), and
   three consecutive blocks reconcile `start + Σdeltas = end` within ±30 trophies. Until that holds,
   the 2317→3000 ledger itself is not auditable; the 1937→2095 block-start reads already disagree with
   the match records by up to ~70 trophies per block.

Short form: **≥54–55% sustained over 500+ matches with the 0-crown-loss share cut by a third**; a
50% arm only touches 3000 by luck (46.7% within 1,000, 81.8% within 10,000) and cannot be expected to
stay there.
