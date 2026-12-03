# simlab — offline evaluation for this bot

A thin harness around [RoyaleSim](https://github.com/RoyaleGym/RoyaleSim) (MIT, `pip install royalesim`), so a
strategy change can be measured in **thousands of matches per hour** instead of 15–25 ladder matches.

Why: the ladder gives 15–25 matches/hour, and detecting a 25%→50% win-rate change needs **57 matches per arm**
(1,376 for +5 pp). The simulator gives ~5.9 matches/s single-core, and it is deterministic.

## Install

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install royalesim scikit-learn        # scikit-learn only for distill.py
```

## Engine facts that cost debugging time (all verified)

| Fact | Detail |
|---|---|
| Coordinates | 18,000 units/tile, arena 18 wide × 32 tall, team 0 = bottom half |
| Tick | 50 ms (20/s); 3:00 regulation + 2:00 overtime |
| Deploy command | `(team, **hand-slot index**, x, y)` — **not** the card id |
| `check_deploy` | returns **0 for OK** (falsy — easy to invert by accident) |
| Deploy reasons | `TOO_EARLY` (13) before ~tick 100; `EMPTY_SLOT` (3) when the slot is empty |
| Tied regulation | `game_over` stays **False** — you must play overtime or every match looks like a draw |
| Command delay | `set_command_delay_ticks(blue, red)` must be called **before** `reset()`; after `reset` it is silently ignored (same bug RoyaleFish documents) |

## Scripts

| file | what it does |
|---|---|
| `sim.py` | Battle wrapper: deck by name, state extraction (players, units, towers, spells) |
| `runner.py` | match loop (decision every 20 ticks), side-swapped paired evaluation, event log |
| `strategies.py` | rule policies + the reference policy used as the fixed opponent |
| `exp1_ladder.py` | card/role ladder: one card added per step, N paired matches each, validity check |
| `exp2_compare.py` | rule teacher vs distilled student |
| `exp3_llm.py` | LLM-as-policy pilot (ollama or any OpenAI-compatible endpoint) |
| `exp4_repo_rules.py` | `autoplay/engine.py`'s cascade ported to the sim + A/B of three proposed fixes |
| `exp5_priors.py` | policy built from measured replay priors (5,000 battles) |
| `opponents.py` | five **reactive** archetype opponents (beatdown/air/cycle/spellbait/siege), each with its own deck, win condition, defence and counterpush — the instrument for opponent-aware claims |
| `live_policies.py` | the shipped strategy (v7.3) ported to the sim on the account's real deck, plus the cycle-only control |
| `adaptive.py` | cycle-only + online deck read (revealed cards) + one archetype switch; `oracle_tag=` for the perfect-read bound |
| `evalutil.py` | the single paired, side-swapped evaluator (see the bug list in the experiment doc) |
| `calib.py` | per-cell calibration of the reactive opponents + the engine's side bias |
| `exp6_adapt.py` | EX6: cycle-only vs v7.3 vs adaptive vs oracle, per archetype (N=150, ~17 min) |
| `diag_tempo.py` | deploys/match per arm — the currency these matches are decided in |
| `probe_legal.py` | measures the legal deploy bands per side (team 0 y 2-14, team 1 y 20-29) |
| `stats_adapt.py` | two-proportion z / p for the EX6 result table |
| `distill.py` | teacher→student distillation (card head + discrete-cell head) |
| `llm_policy.py` | prompt/state rendering, JSON parsing, elixir gate, rule fallback |

Run one experiment:

```bash
N_MATCHES=200 python exp4_repo_rules.py
```

## Results so far

See [`docs/experiments/2026-12-02-sim-lab.md`](../docs/experiments/2026-12-02-sim-lab.md). Headlines:

- The repo's cascade collapses to "cycle the cheapest troop": **zero** defence/spell/push decisions in 200 matches.
- Playing the Giant consistently costs **20–28 pp** of win rate with this deck.
- Cycle-only scores **60–73%** against the same reference, at 0 s and 1.5 s command delay.
- Two local LLMs (35B-A3B at 0.58 s/decision, 9B at 2.3 s) lose **0–7** to the rule bot.
- Distillation transfers the card choice (98.9% agreement) but not the placement (cell MAE 4.6 tiles).

**None of this touches the real device.** `simlab` never talks to the tablet.
