# Search-score audit — 2026-12-04 (offline only; no device attached)

The v6.8.0 card said: score = `3·(dealt−lost) + 0.15·presence + 0.5·surviving_HP`, measured at **91.7%
(55/1/4), 5,495 dealt / 2,224 conceded** against 60 replay opponents, and a live series of **9W/10L (47%)**
was read as the promotion test.

Both halves of that do not survive an audit of the code that actually ran.

## 1. The live series tested a different score

| path | score before this change |
|---|---|
| `simlab/search_policy.py` (what the 91.7% was measured with) | `3·(dealt−lost) + 0.15·presence + 0.5·surviving_HP` |
| `autoplay/cell_planner.py` (what the tablet ran) | `3·(dealt−lost) + 0.15·presence` |

The device planner kept its own copy of the score, and the survivability term was only ever added to the
offline one. A search for `surviving` in the v6.8.0 tree returns `simlab/search_policy.py` only.

**Consequence:** the 9W/10L series is evidence about the *old* score. It cannot promote or reject H1. The
`docs/STATUS.md` sentence "H1 passed offline … promoted as v6.8.0" described a build that never reached the
tablet.

## 2. The live series also only ever chose one cell

`runs/series-v68-*.log` shows every deploy at `(200,837)`. That is tile `(4.5, 12.0)` — candidate #1 of a
fixed four-cell list — for every card, on every decision.

Why: for a cycle deploy with no enemy in range the four candidates tie exactly, and selection was
"first strictly-greater score wins", so the tie kept candidate #1 forever. The kill condition written into
`docs/NEXT-STEPS.md` ("if the chosen cells still collapse to one position, the candidate generator is wrong")
was already met; nobody checked the log for it.

Reproduced offline, on the device code path, with an identical opening state:

| planner | cells chosen for the 8-card deck |
|---|---|
| v6.8.0 (`CRA_PLANNER_LEGACY=1`) | **1/8** — all eight cards to `(200,837)` |
| fixed | **8/8** — role depth + lane per card |

## 3. What changed

- `simlab/search_core.py` — one score implementation (`3·dealt−3·lost + 0.15·presence + 0.5·surviving_HP`),
  imported by both `simlab/search_policy.py` and `autoplay/cell_planner.py`. Drift is now a compile-time
  import, not a copy.
- `autoplay/cell_planner.py` — candidates from corpus medians per card (Archers/Musketeer y≈7, Knight 12,
  Minions 13, Giant/Mini P.E.K.K.A 14; spells on the enemy side), both lanes, deduped to 1.2 tiles; a
  decided tie breaks by recency/usage instead of list order; lanes rotate when both towers are equal.
- `autoplay/live_state.py` — the snapshot is rebuilt so its hand is the **live** hand, slot for slot, and
  unit names are aliased (`Archers`→`Archer`, `Mini P.E.K.K.A`→`MiniPekka`). Before this the rollout could
  score a different card than the one being deployed, and a unit detected over the river aborted the whole
  snapshot. `hand=` is now passed by the planner.
- `autoplay/runner.py` — resets the planner's per-match bookkeeping and logs the chosen cell in the reason
  string, so a collapse is visible in the log without reading coordinates out of a screenshot.
- `simlab/exp6_cellsearch.py` — evaluates the **device** planner inside the replay harness (the previous
  offline number came from a separate implementation).
- `tools/test_cell_planner.py` — four regression checks (hand match, survivability term present, 8/8 cells,
  legacy reproduces the 1-cell collapse).

## 4. Measurements (N=60 replay opponents, 1.5 s command delay)

| arm | win% | W/D/L | damage dealt | damage conceded | distinct cells |
|---|---|---|---|---|---|
| cycle only (rules pick card **and** cell) | 70.0 | 42/0/18 | 7,932 | 6,244 | 1 (its own constant) |
| cycle + v6.8.0 planner (legacy score, first-wins) | 73.3 | 44/0/16 | 7,526 | 5,282 | **1/8** |
| cycle + fixed planner (survivability, diverse cells) | 68.3 | 41/1/18 | **8,591** | 6,380 | **8/8** |
| standalone 1-ply search (picks the card too) | 81.7 | 49/2/9 | 5,174 | **2,216** | — |

Reading:

- **Damage dealt is the metric the card asked for, and the fixed planner is the best of the three cycle-based
  arms on it (+14% over legacy, +8% over rule placement).** It also concedes ~1,100 more than legacy.
- Win rate does not improve (68.3 vs 73.3, n=60, Wilson half-width ≈ ±11 pp). Diversity is not a win-rate lever
  in this harness.
- The standalone search policy's edge is **defence, not damage**: 81.7% with the *lowest* damage dealt of any
  arm and by far the lowest conceded. That is consistent with the earlier note that "much of its edge is
  'concedes little'".

## 5. The 91.7% number does not reproduce

Running the same command against today's corpus and harness gives **81.7% (49/2/9), 5,174 / 2,216**. The
pre-refactor file (`git show HEAD:simlab/search_policy.py`) returns the identical 81.7% — so the refactor is
not the cause. The 91.7% figure was measured under different conditions that were not recorded (corpus slice,
opponent-defence fallback, or delay). **Treat 91.7% and its damage totals as unreproducible; quote 81.7% /
5,174 / 2,216.**

## 6. Status

Mechanically fixed and offline-tested. **Not promoted**: the promotion test needs a live series on the
corrected build (`v6.10.0`), and the tablet was not attached to ADB on 2026-12-04 (USB and wireless both
empty), so no live damage number exists for the corrected planner.

Reproduce:

```bash
python tools/test_cell_planner.py                       # seconds, no device
cd simlab && N_MATCHES=60 python exp6_cellsearch.py     # fixed planner
cd simlab && CRA_PLANNER_LEGACY=1 N_MATCHES=60 python exp6_cellsearch.py   # v6.8.0 arm
cd simlab && N_MATCHES=60 python search_policy.py       # standalone 1-ply
```
