# Architecture — 2026-12-13

What the bot is, how the pieces connect, which instruments are trustworthy, and which parts are known to be wrong.
Every number here was measured on this machine; the file it came from is named so it can be re-run.

## 1. Runtime path

```
adb screencap  ──►  Runner.snap()            ~600 ms/frame, retried 4x on truncated PNG
                      │
                      ├─► _dump()  ── queue ──► writer thread ──► runs/frames/<HHMMSS>/NNNNN.jpg + manifest.jsonl
                      │                                        (only with CRA_DUMP=1)
                      ▼
                    Senses.read(img)  ──►  {elixir, hand[4], enemy_units, threats, towers}
                      │                     hand  = injective assignment over 8 deck cards
                      │                     units = HP-bar detector + optional ONNX units
                      ▼
                    Engine.decide(state, strategy)  ──►  action {card, x, y, reason}
                      ▼
                    Runner._play()  ── tap slot ── tap board ── verify spend ── retry with jitter
                      ▼
                    result screen  ──►  verdict + elixir + deploys/defends  ──►  block summary JSON
```

State that the engine uses but does not own: `_RECENT`, `_MEMT`, `_LASTDEPLOY`, `_RATE`, `_HOLD`, `_LANE`, `_LAST`.
Tests must reset them (`_reset_engine()`), otherwise every fixture leaks into the next.

## 2. Models and assets (and where they must live)

| asset | role | path | notes |
|---|---|---|---|
| `unit.onnx` (12 MB) | 16-class troop detector, 416×416 | `~/.hermes/cra/models/` | restored 2026-12-13 from the BuildABot 1.2.0 wheel |
| `side.onnx` (67 KB) | 16×16 crop → ours/theirs | same | needed because position alone cannot say whose goblin it is |
| `number.onnx` (27 MB) | digit reader | same | **unused so far** — the obvious answer to the elixir-cost badge problem |
| `data/badge_costs.npz` | 4 labelled cost centroids | repo | see §4 |
| `autoplay/deck1.png` | deck screenshot the tile templates are cropped from | repo | goes stale whenever the deck changes |

The venv that used to hold the ONNX files was deleted, which left `MODEL_PATH = None` and made enemy detection
return `[]` **silently**. That is the whole explanation for "threats=0 in every frame" over six blocks: the detector
was never running. Restored; verified 0–8 units/frame at 11 ms/frame.

Backups: `~/.hermes/cra/model-backups/onnx-cnn-20261213-0751.tar.gz` (33 MB) and
`hand-models-20261213-0747.tar.gz` (templates, badge centroids, clusters, deck screenshot).

## 3. Instruments — and what they cost

An instrument that runs on the decision path changes the thing it measures. Measured, not assumed:

| instrument | on | off | verdict |
|---|---|---|---|
| `CRA_DUMP=1`, synchronous save | 26.7% (8W–22L) | 46.7% (14W–16L) | invalid as a win-rate measurement |
| `CRA_DUMP=1`, queued to a writer thread | 33.3% (10W–20L) | — | still ~19 points down, Fisher p≈0.02 vs the four clean blocks |
| `CRA_ONNX_UNITS=1` | 11 ms/frame | — | cheap enough to leave on |

Rule: **win-rate blocks run with dumping off.** Frames are collected in dedicated short runs, and any block with
`CRA_DUMP=1` must not be quoted as a strategy result.

## 4. Hand identity — the measured state of the art

The deck is a 4-of-8 hand, so the four slots must resolve to four *distinct* cards. `cards_hist.assign()` enforces
that by construction (1680 permutations, best total), which means "4 distinct names" is **not** evidence of accuracy —
the honest measure is the per-slot **margin**: best score minus the best other score for that slot, against the
0.12 gate.

Measured on 230 battle frames from `runs/frames/`:

| method | frames clearing the gate |
|---|---|
| colour histograms, full tile | 5.7% |
| colour histograms, cost-aware | 2.6% (distribution improves, margins collapse) |
| colour histograms, art-only crop | 0.0% (tighter crop is worse → framing is not the cause) |
| ORB keypoints, free / cost-aware | 13.8% / 4.3% (3-match lead) |
| k-means 8 clusters, cost purity | **7 of 8 clusters mix costs** — impossible for real cards |

The prior is the giveaway: without a constraint, Fireball is named in 93% of hands and Giant in 86%, against a 50%
chance level. A reader that says "Fireball" nine times in ten is not reading identity; it collapses onto the two
brightest arts.

**What does work is the cost badge.** Threshold the white digit adaptively (a fixed 190 splits every digit into a lit
and a greyed cluster — k=5 produced two separate "4" centroids), cluster, and the four clusters reproduce the deck's
cost proportions 2:2:3:1 (observed 0.315/0.334/0.215/0.136, max deviation 0.07). Costs read off the cluster sheet:
**2/4/3/5**. The smallest cluster votes 92/92 for Giant, which is the only cost-5 card in the deck.

Conclusion: the hand's pixels do not carry identity in any hand-built descriptor, at any crop. The next step is a
**learned** model with labels bootstrapped from the play log — the bot names a card, taps a slot, and the elixir drop
independently confirms that card's cost, so labels are only accepted where intent and spend agree. Every dumped frame
now carries its match-relative `t` in `manifest.jsonl`, which is what makes that join possible.

## 5. Strategy layer

- v9.12 `intercept-in-front`: defenders placed at `threat_y + 40`, `defend_y_min` ~640 (was 800).
- Rule-level tuning is **exhausted**: nine arms (v9.6 → v9.12) all land 46.5–55%; pooled today's clean blocks are
  42W–43L (49.4%).
- Win rate falls as trophies rise (block 4 at ~1,000 = 59.3%, block 6 at ~1,090 = 44.8%), so the ladder is
  self-limiting: 65% at 1,300 cannot come from more of the same configuration.
- The strategy is written against a ~70%-correct hand read. Until identity is fixed, arm changes measure the reader,
  not the plan.

## 6. Objective reality

Trophies are not a function of win rate on this account: at ~1,000 a win pays ~+30 and a loss costs ~−1 to −21, so
15W–15L gained +125. That is why the ladder drifts up while the win rate sits at 50%, and why "win rate > 65%" and
"1,300 trophies" are different problems.

## 7. Operational rules that have cost real matches

- The bot **never** changes the in-game deck; `--deck` only tells the reader what to expect. Check with
  `python tools/equip_check.py` before any non-ladder run.
- Never edit the deck by blind taps: 移除 removes instantly, `使用` adds, and a half-finished edit leaves a 7-card
  deck the game refuses to battle with. See
  `clash-royale-gameplay/references/deck-equip-and-failed-edits.md`.
- Result-screen parsing is the weak link: verdicts on `gold-fallback`, and trophy deltas of +5 on a loss or −84 in
  one match, exist in the logs. Trust the account balance, not the per-match delta.
- `deploys` counts **confirmed** plays only; `deploy_attempts` is now printed beside it, because 24 placement
  attempts over 149 s once reported as 7 deploys.
