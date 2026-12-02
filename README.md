# clash-royale-autoplay

Pixel-only Clash Royale bot for **Samsung SM-X115 / Android 15 / game v17.456** — no game-memory reads, no
root, no card-name OCR. It reads the screen with numpy, decides with a **versioned strategy**, and injects
absolute touches through a persistent `uiautomator2` JSON-RPC socket.

Every strategy is a **versioned data object** (`autoplay/strategy.py` → `strategies/vX.Y.Z.json`, git tag
`vX.Y.Z`), so behaviour can be diffed, tagged and re-run instead of living in if-statements.

## Results (real matches, measured — including the losses)

| version | name | record | what changed |
|---|---|---|---|
| v1.0.0 | timer-push | 0W (all losses) | no sensing; Giant on threshold, cycle at cap |
| v2.0.0 | defend-first | reached overtime | **+ unit sensing** (moving HP bars, static suppression) + threat-routed defence |
| **v3.0.0** | **counterpush-and-spells** | **3W / 6L — best** | counterpush off a surviving unit, Arrows/Fireball on clusters, spell-free cycle, result reader |
| v3.1.0 | lane-pressure | 0W / 3L (worse) | looser push gate, fixed left-lane Giant, forward cycling |
| v3.2.0 | patient-counter | 0W / 2L (worse) | push only at near-full elixir, cycle at the back |
| v4.0.0 | tower-aware | 0W / 2L | reads enemy princess-tower HP bars, pushes the weaker lane, layered defence |
| v4.1.0 | intercept-ahead | 0W / 2L | defenders placed **ahead** of the threat (700-800 band) instead of on our own tower |
| v5.0.0 | air-aware-finisher | 0W / 3L | unit tracking → air detected when a unit crosses the river **away from a bridge**; anti-air defenders; spell a tower whose bar < 35 px |
| **v6.0.0** | **cycle-control** | **not yet played on the ladder** | **Giant is no longer the plan** (it only fires when already ahead); cycle cheap at the back, layered defence, spells cast **forward**. Simulator: **65.0% [58.2–71.3]** vs the shipped v5 rules' **51.0% [44.1–57.8]**, 200 paired matches each at a 1.5 s command delay |

**Goal was 3 consecutive wins. Not achieved.** Longest streak: **1**. Across **21 recorded matches the bot
went 3W–18L** — v3.0.0 (3W–6L) is the only version that ever won; v3.1.0 0W–3L, v3.2.0 0W–2L, v4.0.0 0W–2L,
v4.1.0 0W–2L, v5.0.0 0W–3L. Raw rows: `runs/results.jsonl`.

Two real bugs were found and fixed on the way — the lobby could not dismiss a post-win reward screen, and
defenders were being dropped on top of our own princess tower (y≈838) instead of ahead of the threat. Both
fixes are correct and both are in the code; neither was enough to win, because the bot still cannot evaluate
a trade.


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

## How it sees

| signal | method | accuracy |
|---|---|---|
| elixir | pink pixels on row **y=1312**, x 85..751, 666 px = 10 | ±0.5 |
| hand cards | 8-bit **RGB histogram** per slot vs 8 deck templates | self-check 1.000; live margin +0.15…+0.41 |
| enemy / our units | team-colour masks → long-thin HP bars → **static suppression** | 0 false positives over 33 frames |
| result | position of the 獲勝者 banner (y>500 = our side) + trophy delta | cross-checked against crown pixels |
| navigation | local Vision OCR (對戰 / 確定 / 領取) | no network |

Static suppression is what makes unit sensing work: a bar quantised to `(x//12, y//8)` that repeats in the
previous frame is scenery (tower bars, HUD trim); units move. `h ≤ 3` slivers are always UI trim, and the
band `y<260` (enemy tower bars) / `y>1080` (HUD) is excluded.

## The deck it plays (account-owned, read from the game)

Knight 3 · Firecracker 3 · Minions 3 · Arrows 3 · Fireball 4 · **Giant 5** · Mini P.E.K.K.A 4 · Valkyrie 4
(avg 3.6). Giant is the only win condition and the only 5-cost card, which makes card identity
behaviourally checkable.

## Run

```bash
python -m autoplay --version v3 --matches 3 --max-matches 6 --max-seconds 200
```

Requires `adb` (device authorised), `uiautomator2`, `scipy`, `numpy`, `pillow`, and a local Vision-OCR
binary (`OCR_BIN`, defaults to the macOS `vision_ocr` helper) used for navigation and result reading.

## Layout

```
autoplay/
  strategy.py     versioned strategies v1/v2/v3/v3.1/v3.2 (single source of truth)
  engine.py       decide(state, strategy) -> {card, target, reason}
  senses.py       elixir + card identity + moving HP bars
  cards.py        deck ground truth (names, costs, template grid)
  cards_hist.py   colour-histogram card matching
  fasttouch.py    persistent jsonrpc channel (sticky downTime drags)
  nav.py          OCR-driven menu navigation
  runner.py       match loop, lobby handling, win/loss detection
strategies/       exported JSON per version
tools/            replay check + strategy export
runs/             results.jsonl + per-series logs
```

## Honest limits

- Unit sensing sees **HP bars only** — air vs ground, troop identity and spell radius are unknown.
- No opponent-elixir estimate, so "safe to push" is a proxy.
- King Tower footprint silently rejects drags; all targets are clamped away from it.
- The bot never edits the deck: it plays the 8 cards the account owns.
