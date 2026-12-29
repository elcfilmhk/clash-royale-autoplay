# Result: v7.33 defend-nearest-first (arm 1 of TEAM-3000)

Date: 2026-12-29 (HKT) · Deck: spear-giant (avg 3.4) · Mode: ladder

## What the arm changes

One field on `Strategy`: `defend_lane_mode: str = "width"` (new; default preserves every older arm).

- `"width"` (all arms up to v7.32, including v7.28): DEFEND picks the lane whose **total bar width** is
  largest — `engine.py` `_lane_key = max(_lanes, key=lambda k: sum(u.get("w", 0) for u in _lanes[k]))`.
- `"nearest"` (v7.33): DEFEND picks the lane whose **closest threat is nearest our tower** (max `y`) —
  `max(_lanes, key=lambda k: max(u.get("y", 0) for u in _lanes[k]))`.

Registry `7.33` clones `7.28` (the best measured ladder base) and sets only `defend_lane_mode = "nearest"`.
Gate: `tests/test_defend_lane_v733.py` asserts the only diff from 7.28 is that field and that a wide far
cluster + a single near threat are answered left by 7.28 and right by 7.33; smoke `tools/smoke_strategies.py`
passes (68 strategies × 4 states).

## Why (TEAM-3000-strategy)

From the 2026-12-29 review of ~2,283 DEFEND decisions: 19.2 % see ≥2 threats, 67.9 % of those target
x<400, and wrong-lane modal agreement was 37.1 % (36/97; 74/201). Converting 9 of the 32 sub-120 s losses
would have been 98/177 = 55.4 %. Kill gate: 60 matches, modal-lane agreement must beat 37.1 % by ≥10 pp.

## What ran — block run7 (partial)

- Started 15:03 HKT: `python -m autoplay --mode ladder --deck spear-giant --version 7.33 --max-matches 30 --attended`
  (log `~/.hermes/cra/daily/2026-12-29-ladder-run7.out`, PID 82678).
- **9W–9L in 18 completed results** (matches 1–18). Matches 19–27 started but returned no result.
- **16:22 HKT the game client dropped** (Android home; an earlier relaunch opened YouTube via a store link).
  The in-game news screen then showed **"Maintenance break … Soon!"** with the Reload button, and the client
  would not enter the lobby again. Matches 19–27 were lost to the break (`could not start a battle` /
  `no result detected; retrying`), not to strategy.
- Runner killed 16:27 to pause. Watcher `~/.hermes/cra/maintenance-watch.log` polls every 90 s and taps
  Reload while the banner is up; at 17:50 it read **"Estimated time 15m"**.
- Official cross-check: Supercell Support "Maintenance Breaks" — *battles are disabled until the break is
  over*. No scheduled-maintenance post on the official Clash Royale blog; Supercell publishes no live
  status feed.

n=18 is far below the 60-match gate and the maintenance window contaminated the tail — **no verdict on
v7.33**. Resume with a fresh 30-match block once the lobby returns.

## State at pause (2317 trophies)

- Prior blocks today (v7.28.0): 6 blocks, **89W–88L (50.3 %, n=177, CI 43.0–57.6)**.
- Claims today: 榮耀之路 (lobby `領取獎勵`) 12 rewards → CL 184→219, gold 202,791→241,146, rare wildcards
  85→95, common 327→347; trophies 2286→2317 (partly the stray draft, +31).
- Deck: no card copy-ready (Archers 206/1000 closest); gold 241,146 and both wildcard pools held.
- Meta: `docs/TEAM-3000-*.md` (team review of 2026-12-29).

## After maintenance (18:07 lobby back): block run7b + block 8

Maintenance ended 18:07 (lobby back). A 12-match v7.33 block was already running when the lobby
returned (runner 8644, log `2026-12-29-ladder-run7b.out`, `--matches 12 --max-matches 12`; not launched
by the loop — it appeared at 18:10 after the break):

- **10 results, 6W–4L (60 %)** — runs: L W W W W L W L L W, longest streak 4. Trophies 2392 → 2386.
- Two `no result detected` retries (match 2 was attempted 3×; one was a 28 s / 18-frame stale read
  discarded) — so 12 attempts produced 10 results.
- Match 10 win log: 38 deploys, 7 defends, 201 s, 11.4 deploys/min; `[!] defence-starved` warning.
- Pooled v7.33 so far: run7 9W–9L (18) + run7b 6W–4L (10) = **15W–13L (53.6 %, n=28)** — still below
  the 60-match gate and not distinguishable from v7.28's 50.3 %.

**Block 8** launched 18:5x HKT from the lobby (runner 13825, `--version 7.33 --deck spear-giant
--max-matches 30`, log `2026-12-29-ladder-run8.out`) to push the v7.33 sample toward 60.

## Verdict — v7.33 KILLED (block 8: 10W–20L, 33.3 %)

Block 8 finished 20:30: **10W–20L (33.3 %)** over 30 matches; trophies **2386 → 2300 (−86)**. Many
`[!] defence-starved` warnings.

- Pooled v7.33: run7 9W–9L (18) + run7b 6W–4L (10) + run8 10W–20L (30) = **25W–33L (43.1 %, n=58)**
  vs v7.28 today **89W–88L (50.3 %, n=177)**. The arm fails the gate (it must beat 37.1 % lane agreement
  by ≥10 pp and lift win % to ≥55 %); it did neither and the sign is negative.
- Action: **revert to v7.28** (`defend_lane_mode` default `"width"`), block 9 launched 20:3x with
  `--version 7.28` (runner 26339, log `2026-12-29-ladder-run9.out`).
- Next levers per TEAM-3000: nothing in policy has moved the rate; the deck is level-capped (six 9級,
  Archers 206/1000, rare 95/200, common 347/800) — free-copy levers (join a clan for rare requests) and
  collection/trophy-road claims are the remaining actions; any further policy arm should be one
  variable on v7.28 and pre-registered.
