# Experiment 2026-12-05 — opponent-adaptive strategy against a reactive opponent model

**Question.** Should the bot change its behaviour depending on the opponent's deck? The user asked for
this twice ("the strategy may need to change for the opponent's strategy, their card combo, and their
levels"), and it was blocked on an instrument: `replay_opponents.py` scripts a human's plays and cannot
react, and `archetypes.py` reads only a 74-82% spread across deck types, which is too narrow to test
adaptation.

**Answer, in one line.** With an accurate deck read (92-100%) and tempo-neutral switches, adaptation did
**not** beat the best fixed policy on any archetype and **significantly lost** on one (beatdown, -14.7 pp,
p≈0.006). The instrument is now good enough to say that, which is the durable result.

---

## 1. What was built

| file | what it is |
|---|---|
| `simlab/opponents.py` | five **reactive** archetypes (beatdown / air / cycle-hog / spellbait / siege), each with its own 8-card deck, its own win condition, an air-aware defence that reacts to our board, a counterpush, and an elixir bank for the win condition |
| `simlab/live_policies.py` | the **shipped** policy (v7.3) ported to the simulator on the deck the account actually owns, plus the cycle-only control |
| `simlab/adaptive.py` | the candidate: cycle-only + an online `DeckRead` (revealed cards only) + one archetype-conditioned switch; `oracle_tag=` forces the true archetype from tick 0 |
| `simlab/evalutil.py` | one paired, side-swapped evaluator — because two earlier scripts counted the wrong team's win |
| `simlab/exp6_adapt.py` | the experiment (writes `adapt_results.json`, log in `runs/exp6_n150.log`) |
| `simlab/calib.py` | per-cell calibration of the instrument + the engine's side bias |
| `simlab/diag_tempo.py` | deploys/match per arm (the currency these matches are decided in) |
| `simlab/probe_legal.py` | measures the legal deploy bands (the geometry claim below) |
| `simlab/stats_adapt.py` | significance (two-proportion z, p) for every cell of the result table |

### The instrument can discriminate now

Fixed policies vs the five reactive archetypes (N=150 paired, sides swapped, 1.5 s command delay):

| archetype | cycle-only | v7.3 (shipped) |
|---|---|---|
| beatdown | 76.7 [69.3-82.7] | 4.0 [1.8-8.5] |
| air | 85.3 [78.8-90.1] | 8.7 [5.1-14.3] |
| cycle/hog | 98.0 [94.3-99.3] | 20.7 [15.0-27.8] |
| spellbait | 62.0 [54.0-69.4] | 0.0 [0.0-2.5] |
| siege | 93.3 [88.2-96.3] | 13.3 [8.8-19.7] |

Spread across decks: **36 pp** for cycle-only (62.0-98.0) against the replay harness's 8 pp. `v7.3`, the
policy that actually ships, loses to every one of them — which is consistent with its 40% live record and
says the live bot's problem is not "which archetype" but that hold-and-defend starves the board.

## 2. The experiment

Arms, all on the account's deck (`Knight, Archer, Minions, Arrows, Fireball, Giant, MiniPekka, Musketeer`):

| arm | what it is |
|---|---|
| `cycle-only` | cheapest troop at the back, nothing else — the best fixed policy measured (v6.3 semantics) |
| `adaptive` | cycle-only + one switch chosen by the online deck read |
| `oracle` | the same code told the true archetype at tick 0 — the upper bound for the switches alone |
| `v7.3` | the shipped policy (context) |

Every switch is a **reordering or a placement**, never an extra deploy: an earlier "intercept the air
threat" switch that added defence took cycle-only from 82.5% to 42.5% against the air archetype, which is
the same lesson the live series already recorded (every loss dealt 0 tower damage; defence eats the push).

| archetype | switch | cycle-only | adaptive | oracle | read acc |
|---|---|---|---|---|---|
| beatdown | save MiniPekka until a tank is in our half, then send it first | **76.7** | 62.0 | 50.7 | 92% |
| air | churn an anti-air body first | 85.3 | 82.0 | 82.0 | 100% |
| cycle/hog | none (mirror the tempo war) | 98.0 | 98.0 | 98.0 | 100% |
| spellbait | concentrate on the weaker tower | **62.0** | 53.3 | 58.7 | 100% |
| siege | churn the lane away from their building | 93.3 | 87.3 | 86.7 | 100% |

Identification coverage was **100%** in every cell — the read formed on every match, so the counters
(`adapt:beatdown:save-killer` 2,596 … `adapt:siege:far-lane` 5,459) prove the switches fired. This is not
a "the branch never ran" null result.

**Beatdown is a real regression**: 76.7% → 62.0%, z≈2.8, p≈0.006, and the damage column agrees
(7,824 dealt / 5,707 conceded → 7,318 / 6,413). Cause is visible in the tempo diagnostic: deploys/match
28.8 → 27.6, and the card being withheld (MiniPekka, 1,390 HP) is the one that kills their Golem. The
policy spent its best defensive card's *tempo value* to buy a defensive value it rarely needed.

**The oracle is worse than the online read against beatdown** (50.7 vs 62.0): knowing the deck on tick 0
means activating the switch before a tank exists, i.e. withholding the best card for the longest time.
An "adaptive" bot that acts early on a deck read is worse than one that acts when the threat appears —
that is the single most useful detail in this table.

## 3. Read it against what was already known

* Cheap churn remains the best policy on this deck — fourth independent confirmation (live v6.3 40% vs
  elaborate rule sets, sim 98.3% vs the self-written reference, replay opponents 66.7% vs v5 45%, now
  62-98% vs five reactive archetypes).
* The damage column, not the win column, is what identifies a bad switch (beatdown: dealt down, conceded
  up).
* Deck identification is not the bottleneck: a cost-weighted read of revealed cards hits 92-100% within a
  few reveals. Any future adaptive work should assume the read is solved and spend its effort on switches
  that do not cost tempo.

## 4. What this changes

1. **Do not ship an adaptive layer.** Measured, on an instrument that can now discriminate. The live
   board's "raise the win rate above 50%" should be answered with deck/levels or a learned policy, not
   with archetype switches.
2. **The reactive archetypes are the new evaluation instrument** for anything that claims to be
   opponent-aware: `python calib.py` for the fixed arms, `python exp6_adapt.py` for a new candidate.
3. **Harness bugs found and fixed while building this** (they invalidated some prior numbers):
   * team 1's deploy band was clamped to `y >= 17.0`, which is **water** — those commands were rejected by
     `check_deploy` and silently dropped. Measured bands: team 0 `y 2-14`, team 1 `y 20-29`
     (`probe_legal.py`). Fixed in `runner.py`, `leaderboard.py`, `exp4_repo_rules.py`, `search_policy.py`.
   * two evaluation scripts counted the *other* team's win because the swap branch assigned `mine`
     without swapping it; `evalutil.py` is now the single implementation.
   * `simlab/sim.py`'s `OUR_DECK` is still `Firecracker/Valkyrie`, which the account does not own. Every
     experiment here passes the real deck explicitly; the default should be corrected before the next
     experiment that relies on it.
   * the engine has a side bias (identical policy both sides: team 0 wins 14/40, team 1 25/40, 1 draw), so
     only paired, side-swapped numbers mean anything.

## 5. Reproduce

```bash
cd simlab
N_MATCHES=60  python calib.py            # instrument check + side bias
N_MATCHES=150 python exp6_adapt.py       # the table above (~17 min)
N_MATCHES=40 ARCH=beatdown python diag_tempo.py
python stats_adapt.py                    # two-proportion z / p for every cell in the table
```

Raw log: `runs/exp6_n150.log`; machine-readable: `simlab/adapt_results.json`.
