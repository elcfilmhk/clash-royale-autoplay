# Next steps — plan before changes (2026-12-04)

Written *before* touching the code again, per the review rule: a change has to state its hypothesis, its test
and its kill condition up front, otherwise the result gets rationalised afterwards.

> **Execution note — 2026-12-07.** Code order now follows `ARCHITECTURE-v3.md` §4: shared contract and
> environments, then league/ELO, then collection completion. This file remains the specification for
> live-policy hypotheses and their kill conditions.

Context: **45W–97L (31.7%) over 142 live matches; M1 (5 straight) not reached, best streak 4.** The rule family
is exhausted — every variant that slows the cycle loses more, and defence as implemented is a losing trade.
Full evidence in [`CONCLUSION-2026-12-03.md`](CONCLUSION-2026-12-03.md).

## 0. Baseline to beat

| version | live record | note |
|---|---|---|
| **v6.3.0 cycle-only** | **27W/40L (40%)** | frozen baseline |
| v6.7.0 fast-cycle (5.0 elixir) | 2W/5L | rejected — faster cycling did not help |
| v6.6.0 paired-cycle (8.5 elixir) | 1W/12L | rejected — starved the board |
| v6.5.0 cycle+defence | 6W/14L | rejected — defence ate the elixir |

A change is only kept if it beats **v6.3's 40%** on ≥40 live matches, or if it is a non-policy capability
(collection reading, diagnostics) that removes a known blind spot.

## 1. Win rate first, streaks second

Streak targets are downstream of win rate: at 40% five-in-a-row is ~1% per attempt, at 60% it is ~8%. So the
next policy work targets the **damage-dealt column**, not the streak.

### H1 — Search with a survivability term (code merged; live promotion outstanding)

- **Hypothesis:** the 1-ply planner's failure live was scoring, not lookahead. Adding "HP still alive at the
  horizon" stops it choosing cells where the troop dies for nothing.
- **Change:** the score lives once in `simlab/search_core.py` and is imported by both
  `autoplay/cell_planner.py` and `simlab/search_policy.py`: `3·(dealt−lost) + 0.15·presence +
  0.5·surviving_HP`.
- **Test:** N=60 replay opponents, compare damage dealt AND damage conceded against the 86.7% / 5,519–2,320
  baseline; promote to the device only if damage dealt does not fall.
- **Kill:** if the chosen cells still collapse to one position, the candidate generator is wrong, not the score
  — then the next change is candidate diversity (one back / one mid / one defensive per lane), not more weights.

### H2 — Deck change from the card plan (after H1)

- **Hypothesis:** the three-crown races are decided by card levels and the current deck has no reliable
  tower-damage card at our levels (Giant 5 is the only win condition and it is often the worst play).
- **Test:** once levels are read (H4), pick the highest-level win condition we own and re-run the paired
  leaderboard; a deck is admissible only if it beats the current deck at N=200 in-sim **and** does not reduce
  deploys/min on the device.
- **Kill:** no deck beats the current one in-sim → the problem is decision-making, not the deck, and H1 becomes
  the only route.

### H3 — Opponent-adaptive behaviour (parked)

Blocked by measurement, not by idea: the replay harness gives 74–82% against every archetype
(`simlab/archetypes.py`), so it cannot show what adaptation would fix. Parked until an opponent model can
react; do not spend device matches on it.

## 2. Collection and levels (turns "strategy by level" into something testable)

### H4 — Levels, identity, and copies

- Levels are readable (`tools/read_collection.py`, Apple Vision OCR).
- Identity/levels are partially populated in `data/collection.json`; the current-ladder deck and newer level
  evidence live in `data/decks.json`. Copies are still incomplete.
- Missing piece is one reconciled collection snapshot that agrees with the in-game deck.
- **Done when** `data/collection.json` has `name → {level, copies}` and `docs/CARD-PLAN.md` quotes real levels.

## 3. Instrumentation (no behaviour change)

- Keep the exit-screen dump (`runs/miss-*.jpg` + OCR tokens) — it is what proved the 34-second losses are real
  result screens rather than detection artifacts.
- Record **damage dealt/conceded per match** as the primary metric for policy work; win/loss alone hides the
  all-or-nothing split (wins ~14k dealt, losses exactly 0).

## 4. Order of work

1. ~~`cr/contract.py` and the sim/live observation adapters (v3 Step 1).~~
2. ~~League + ELO (v3 Step 2).~~
3. ~~Finish H4's reconciled collection snapshot.~~
4. ~~Implement v3 Step 3's opponent belief state.~~
5. Materialise sampled hidden hands into a rollout using the existing reactive archetype opponents, then run
   the v3 Step 4 ranking test.
6. Run H1's controlled live promotion test when the tablet is available.
7. Re-evaluate M1 only when a policy holds >50% over 40 live matches.
