# clash-royale-autoplay

Pixel-only Clash Royale bot for **Samsung SM-X115 / Android 15 / game v17.456** — no game-memory reads, no
root, no card-name OCR. It reads the screen with numpy, decides with a **versioned strategy**, and injects
absolute touches through a persistent `uiautomator2` JSON-RPC socket.

Every strategy is a **versioned data object** (`autoplay/strategy.py` → `strategies/vX.Y.Z.json`, git tag
`vX.Y.Z`), so behaviour can be diffed, tagged and re-run instead of living in if-statements.

## Rewards

Free rewards (Royale Pass free column, collection level, shop free pack, chests) are mapped in
**`docs/REWARDS-MAP.md`**, with the traps that cost real claims — including the paid-only centre button that
made every automated run report "nothing to claim". Collector: `tools/claim_rewards.py` (`--pass` drains the
pass free column).

## Results (real matches, measured — including the losses)

| version | name | live record | what changed |
|---|---|---|---|
| v1.0.0 | timer-push | 0W | no sensing; Giant on threshold, cycle at cap |
| v2.0.0 | defend-first | reached overtime | + unit sensing (moving HP bars) + threat-routed defence |
| v3.0.0 | counterpush-and-spells | 3W / 6L | counterpush, spells on clusters, result reader |
| v3.1.0 | lane-pressure | 0W / 3L | looser push gate |
| v3.2.0 | patient-counter | 0W / 2L | push at near-full elixir |
| v4.0.0 | tower-aware | 0W / 2L | reads enemy tower bars, pushes the weaker lane |
| v4.1.0 | intercept-ahead | 0W / 2L | defenders ahead of the threat, not on our tower |
| v5.0.0 | air-aware-finisher | 1W / 7L | unit tracking, anti-air, spell a low tower |
| v6.0.0 | cycle-control | 0W / 3L | Giant stops being the plan; cycle cheap at the back |
| v6.1.0 | gate-half-clear | 1W / 3L | push only when the field is half clear |
| v6.2.0 | pressure | 4W / 1L | bridge pressure when no threats |
| **v6.3.0** | **cycle-only** | **10W / 4L** | **defence and spells disabled** — a plain cheapest-card cycle at 6 elixir, plus ONNX enemy sensing |
| v6.4.0 | cycle-only+cell-search | **0W / 1L** | v6.3, but the simulator chooses **where** the card lands — it collapsed onto one forward cell and every troop died there; score needs a survivability term |

**Milestone 1 — 5 consecutive wins: not yet. Best so far: 4** (v7.24). The earlier three-win run was v6.3.0:
32/31/34 deploys, **0 defends in all three**, damage ~14,200 vs 1,700–4,800
(`runs/series-v63-three-wins.log`).
Cumulative live record across 52 matches: **19W–33L**, with v6.3.0 accounting for 10 of the 19 wins.

The decisive change was not a new rule — it was **removing** rules. Against 60 real human attack sequences in
RoyaleSim, cycle-only scored 66.7% while v5/v6/v6.1/v6.2 scored 40–45%; on the ladder the same simplification
turned a 3W–18L bot into a 10W–4L one.

**Conclusion after 142 live matches (45W-97L): M1 is not reached — best streak 4. Read
[`docs/CONCLUSION-2026-12-03.md`](docs/CONCLUSION-2026-12-03.md) before running more series: the rule family
tops out around 40% and the next levers are card levels and a search score that survives live play.**
Planned changes, with hypothesis and kill condition for each: [`docs/NEXT-STEPS.md`](docs/NEXT-STEPS.md).
Stored deck combos and the deck-switch procedure: [`docs/DECKS.md`](docs/DECKS.md).

**Current state of the project, all measured findings and the retractions:
[`docs/STATUS.md`](docs/STATUS.md).**

## Offline lab — why the losses are structural (2026-12-02)

The strategy now has an offline counterpart: [`simlab/`](simlab/) runs the deck in
[RoyaleSim](https://github.com/RoyaleGym/RoyaleSim) (deterministic, MIT) at **~5.9 matches/s single-core**,
against the tablet's 15–25 matches/hour. That makes strategy questions answerable in minutes. What it found:

- **The five-rule cascade collapses to "cycle the cheapest troop".** Ported faithfully (`simlab/exp4_repo_rules.py`),
  it logged **zero** defence, spell, counterpush and push decisions across 200 matches — the enemy never
  reaches our half before our cycling units meet them, spells need 7.5 elixir that the 9.5 cycle threshold
  prevents, and `giant_max_enemy_units: 0` requires an empty enemy board.
- **The Giant is a net negative with this deck.** Giving the push a working elixir reserve takes it from
  0.0 to 3.3–5.6 Giants/match and *lowers* the win rate by 20–28 pp. Cycle-only scores 60–73% against the
  same reference; the repo's rules sit at ~50%.
- **Both local LLMs lose to the rule bot**: 35B-A3B (0.58 s/decision) 0W–4L, 9B (2.3 s) 0W–3L, with 100% valid
  JSON. The problem is not the model, it is that they play the same losing plan.
- **A harness bug worth knowing**: `set_command_delay_ticks()` after `reset()` is silently ignored, so the first
  runs measured a zero-latency game. With the real 1.5 s delay the ordering holds and the gaps widen.

Win rates are tracked by [`simlab/leaderboard.py`](simlab/leaderboard.py) (paired matches, Wilson 95% CI,
appended to `simlab/leaderboard-history.jsonl`). A weekly cron job runs it every Monday 09:00 and reports the
movement, so a strategy change has to earn its place against the previous week's interval.

Read: [`docs/PLAN-v2.md`](docs/PLAN-v2.md) (what we do next), [`docs/experiments/2026-12-02-sim-lab.md`](docs/experiments/2026-12-02-sim-lab.md)
(all numbers), [`docs/LANDSCAPE.md`](docs/LANDSCAPE.md) (what RoyaleFish, RoyaleSim, ClashRoyaleAi, BuildABot and 12
others already solved — and what we should adopt instead of rebuilding).

Why it loses: it defends with a single card and no layering, pushes Giant without knowing whether the
opponent can afford to defend, has no card-level identity for enemy troops (air vs ground), no opponent
elixir estimate, and its elixir read carries ±0.5 error. It wins the matches where the opponent
over-commits and it happens to have the right card in hand.

## Diagnostic that ended the tuning loop

A per-tick probe (`tools/tower_probe.py` pattern) logging both princess-tower bar widths during a live
match produced the decisive evidence:

```
t    elix   enemy towers w   our towers w   action
1.2  10.00        (83, 83)          (83,)    PUSH Giant
21.0  6.85        (83, 83)          (83,)    DEFEND x=228 w=20
39.0 10.00        (83, 83)       (70, 30)   DEFEND x=192 w=19
46.7  8.44        (83, 83)             ()   hold
```

- **The enemy towers never leave `(83, 83)` — the bot never damages an enemy tower in an entire match.**
  Every Giant push dies to the defence it walks into.
- **Ours go from `(83,)` to `()` inside 46 s** — two princess towers lost before the match is a third done.

So the failure is not placement or thresholds: the bot cannot break through (it never supports a push with
the elixir to spare) and cannot hold (it answers one detected bar at a time, and detection is sparse). That
is a perception/decision-fidelity wall, not a parameter one, and it is where the tuning stopped.

## Milestones and the review rule

| milestone | target | status |
|---|---|---|
| M1 | **5 consecutive ladder wins** | best so far **4** |
| M2 | **7 consecutive wins** | not started — gated on M1 |
| ongoing | card collection + upgrade plan | `docs/CARD-PLAN.md`, 4 unlocks from a Giant+Graveyard meta deck |
| weekly | strategy review | Mondays 09:00: paired leaderboard **and** 60 real-replay opponents |

A candidate only counts if its 95% interval sits entirely above the previous version's point estimate; anything
inside the interval is noise. Runs with N<100 are smoke tests and never enter `leaderboard-history.jsonl`.

## How it sees

| signal | method | accuracy |
|---|---|---|
| elixir | pink pixels on row **y=1312**, x 85..751, 666 px = 10 | ±0.5 |
| hand cards | 8-bit **RGB histogram** per slot vs 8 deck templates | self-check 1.000; live margin +0.15…+0.41 |
| enemy troops | **`unit.onnx` + `side.onnx`** (BuildABot, 416×416, onnxruntime) — 16 classes | 5–13 troops/frame vs **0–1** from HP bars on the same frames |
| our units | moving HP bars + static suppression | 0 false positives over 33 frames |
| towers | HP-bar widths, left/right slot split at x=400 | ±1 bar |
| result | 獲勝者 banner position + trophy delta | cross-checked against crown pixels |
| navigation | local Apple **Vision OCR** (`vision_ocr`) | no network |
| card levels | Vision OCR on the collection grid (`tools/read_collection.py`) | 6/6 cards on the first screen |

The HP-bar detector alone was the bug behind the 3W–18L record: on 35 frames from a real match it reported
**0–1 enemy units** while the frame contained a P.E.K.K.A, a Musketeer and Goblins. Position cannot tell a
Goblin that crossed the river from our own Knight either, hence the separate `side.onnx` head.

## Run

```bash
# live series (attended only — the runner refuses without --attended)
CRA_ONNX_UNITS=1 python -m autoplay --version v6.3 --matches 5 --max-matches 14 --attended
CRA_ONNX_UNITS=1 python -m autoplay --version v6.4 --matches 5 --attended   # + search-chosen cell

# offline lab
cd simlab && N_MATCHES=200 DELAY=30 python leaderboard.py     # paired vs the reference, Wilson CI
cd simlab && N_MATCHES=60 python replay_opponents.py          # 60 real human attack sequences
cd simlab && N_MATCHES=60 python search_policy.py             # 1-ply search, 86.7% offline
cd simlab && N_MATCHES=120 POLICY=cycle python archetypes.py  # win rate per opponent deck type

# collection / card plan
python tools/read_collection.py          # Apple Vision OCR -> levels + copies, crops tiles
python tools/collection_plan.py          # unlock + request + upgrade order
```

Requires `adb`, `uiautomator2`, `scipy`, `numpy`, `pillow`, `onnxruntime`, `royalesim`, and the macOS Vision
helper (`OCR_BIN`, default `/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr`).

## Layout

```
autoplay/
  strategy.py      versioned strategies v1 … v6.4.0 (single source of truth)
  engine.py        decide(state, strategy) -> {card, target, reason}
  senses.py        elixir + hand + HP bars (+ optional ONNX second opinion)
  onnx_units.py    unit.onnx/side.onnx enemy detection
  live_state.py    pixel state -> RoyaleSim snapshot (reset spawns/tower_hp/elixir)
  cell_planner.py  rules pick the card, the simulator picks the cell
  runner.py        match loop, lobby handling, streak, result detection
cr/                shared contract, sim/live adapters, ELO league, and opponent belief state
simlab/            RoyaleSim lab: leaderboard, replay opponents, search, distill, archetypes
strategies/        exported JSON per version
tools/             collection OCR, card plan, replay check, strategy export, tower probe
docs/              STATUS.md (state), ARCHITECTURE-v3.md, CARD-PLAN.md, LANDSCAPE.md, experiments/
runs/              results.jsonl + every series log
```

## Honest limits

- **Search-chosen placement is new and unmeasured live.** Offline it is the strongest policy (86.7% vs real
  replay opponents), but the snapshot is approximate: unit HP is assumed full, the opponent's hand and elixir
  are unknown, and missed detections are missed.
- **The owned-card census is reconciled** at 19/124 with levels and copy counters; the Nov-2026 meta plan is
  still directional rather than a guarantee.
- Replay opponents **do not react** — their win rates are a proxy, not a forecast; the archetype screen
  (74–82% across deck types) shows the harness cannot test adaptation.
- No opponent-elixir estimate, so "safe to push" is a proxy.
- King Tower footprint silently rejects drags; all targets are clamped away from it.
- **ToS**: ranked automation is against Supercell's terms. The runner requires `--attended`, and there is
  deliberately no unattended/cron entry point.
