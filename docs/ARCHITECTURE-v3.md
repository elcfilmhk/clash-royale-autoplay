# ARCHITECTURE v3 — 2026-12-07

Written after reviewing the whole repo (`autoplay/`, `simlab/`, `tools/`, `docs/`, the recorded `runs/` series) against
the question: *what structure would let an LLM and reinforcement learning actually improve this bot?*

Supersedes `docs/PLAN-v2.md` §3 (workstream list). Keeps its evidence base; changes the shape of the code.
`docs/STATUS.md` remains the state-of-the-project. `docs/NEXT-STEPS.md` remains the live-policy plan and is
**not** cancelled — v3 sits above it and reorders the work.

Status: **Steps 1-3 and H4 implemented; steps 4-6 remain research.** Step 1 keeps the old live path in
production; Step 2 adds a paired offline league with ELO and Wilson intervals; Step 3 adds an opponent belief
state; H4 has a reconciled 19-card collection snapshot. Every later step still carries an acceptance test and
kill condition, in the same spirit as `NEXT-STEPS.md`.

---

## 0. Why v2's shape cannot host RL

Six findings from the review, each with the file that shows it.

| # | Finding | Evidence |
|---|---|---|
| 1 | **There is no learning loop in the project at all.** No torch, no gym, no PPO, no reward, no self-play, no ELO anywhere in the tree. What exists is rules (`autoplay/engine.py`), a 1-ply search (`simlab/search_policy.py`), and sklearn trees imitating a *rule* teacher (`simlab/distill.py`). | `grep -rniE "torch\|gym\|PPO\|reward\|self.play\|elo"` over the repo: zero hits outside `.venv` |
| 2 | **The evaluation harness cannot rank policies, so it cannot train one.** The replay side has no reaction model and its defence fallback found an enemy in its own half in **0 of 147k calls**, so "every candidate appears to win ~100%". The other yardstick, `strategies.reference()`, is a bot we wrote. | `simlab/replay_opponents.py` docstring, STATUS |
| 3 | **Rules are duplicated across sim and live.** The *score* duplication was fixed by #5: `simlab/search_core.py` is the single implementation, imported by both `autoplay/cell_planner.py` and `simlab/search_policy.py`. The *policy* duplication remains: `autoplay/engine.py` and `simlab/exp4_repo_rules.py` are two hand-maintained copies of the same cascade, and `exp4` needs branch counters to prove which rules fire. Same drift class, one layer up. | `engine.py` vs `exp4_repo_rules.py` |
| 4 | **Sim and live do not produce the same observation.** `cell_planner.refine()` passes `hp=None` for every unit, a fixed `[4824, 3052, 3052]` tower table, no opponent hand, no opponent elixir. `live_state.build()` sets the opponent to 5000 elixir by fiat. A policy trained in sim sees fields the device never supplies. | `autoplay/cell_planner.py:230-257`, `autoplay/live_state.py:87` |
| 5 | **Hidden information is unmodelled.** `docs/PLAN-v2.md` W4 (public-information sampling) is still unstarted. It is a precondition for search *and* for RL, not an optional extra. | `PLAN-v2.md` §3 W4 |
| 6 | **The LLM sits in the wrong role.** Measured 0W–4L (35B) and 0W–3L (9B) as a policy, at 0.58–2.3 s/decision against a 1–2 Hz control loop. W7 already says "proposer, not player"; `simlab/llm_policy.py` still ships it as a player. | `simlab/exp3_llm.py`, `llm_policy.py` |

Two results from the existing work constrain everything below and must not be re-litigated:

- **The Giant is net-negative with this deck** (−20–28 pp when actually played). RL will not fix a deck; it
  will learn to avoid the win condition. Deck work (NEXT-STEPS H2/H4) is a parallel track, not a follow-up.
- **Removing rules beat adding rules**, live and in sim. Nothing in v3 re-adds rules to the live path.

---

## 1. Target architecture

```
cr/                          one package; BOTH live and sim import it
  contract.py                Obs / Action / legal_actions()   ← single schema, the whole point of step 1
  belief.py                  opponent elixir, hand-cycle, unit tracker → determinized samples
  env/
    base.py                  Env protocol: reset() / step(action) / observe() / legal_actions()
    sim_env.py               RoyaleSim, vectorised across 12 processes
    live_env.py              pixels → the same Obs, unknowns masked (not faked)
  policy/
    rules.py                 the existing cascade, kept ONLY as a league opponent
    search.py                1-ply → MCTS over sampled hidden states (teacher)
    net.py                   small policy+value net, torch, <5 ms (student)
  league/
    opponents.py             frozen checkpoints + archetypes + replay-scripted + rules
    elo.py                   paired matches, Wilson CI, promotion gate
  llm/
    critic.py                offline loss review, reward-shaping proposals
    proposer.py              top-k candidate pruning for search
autoplay/                    thin: perception + touch + runner. NO decision logic.
simlab/                      experiments; all of them go through cr.env + cr.league
strategies/                  unchanged (league opponent configs)
```

The load-bearing idea is the first box. Everything else is standard; the reason v2 could not host learning
is that `Obs` did not exist as a shared type, so the sim/live gap was invisible until a live series exposed
it (v6.4.0: 86.7% offline, 0W/1L live).

### 1.1 Where the LLM goes

Not in the control loop. Three offline roles, in decreasing certainty:

1. **Critic** (`cr/llm/critic.py`) — per-match review of a loss: given the event log and the tower-HP trace,
   name the single decision that cost the tower. Cheap (one call per match, not per decision), and it
   produces the hypotheses that `NEXT-STEPS.md` currently asks a human to write. This is the highest-value
   use and needs no new infrastructure beyond the event log `runner.play_match` already returns.
2. **Proposer** (`cr/llm/proposer.py`) — given the Obs rendered as text, return the top-5 candidate plays to
   simulate, so search spends its rollout budget on plausible cells instead of 8 fixed ones. Must be
   measured against the fixed candidate set; if it does not beat it in the league, delete it.
3. **Reward-shaping author** — propose shaped-reward terms, each one judged by the league, never by live play.

Explicitly **not**: a policy. `simlab/llm_policy.py` moves to `cr/policy/llm_baseline.py` and stays in the
repo as the measured-negative control it is.

### 1.2 Where RL goes, and in what order

RL is step 6, not step 1. The order is forced by dependencies, not preference:

1. contract + envs — closes the sim/live gap (finding 4)
2. league + ELO — makes win rate mean something (finding 2)
3. belief state — makes search and RL robust to hidden info (finding 5)
4. search over determinized states — produces a *strong* teacher
5. distill **search** into `policy/net.py`, classifying over legal tiles — fixes the 4.6-tile regression error
   that sank the first distillation
6. RL fine-tune (PPO / policy-gradient on self-play) with shaped reward, league-judged

Hardware reality check: M6, 12 cores, 32 GB, no torch installed. `simlab` measures ~5.9 matches/s
single-core, so 12 workers ≈ 50–70 matches/s ≈ 200k matches/hour. That is ample for a small net and
nowhere near enough for a transformer over entity tokens. Target: MLP or single attention layer over
~30 entity features, obs dim < 200.

---

## 2. Step 1 in detail — `cr/contract.py` + `cr/env/`

This is the only step with no research content, and it is the one that unblocks everything else. It is
deliberately boring.

### 2.1 The observation

One dataclass, produced identically by both envs. Every field that the device cannot measure is `None`
**and** accompanied by a mask flag, so a net can learn "unknown" instead of inheriting a fabricated value.

```python
# cr/contract.py
from dataclasses import dataclass, field

ARENA_W, ARENA_H = 18, 32          # tiles
MAX_UNITS = 40                     # truncate longest-first by HP; pad with zeros

@dataclass(frozen=True)
class UnitObs:
    team: int                      # 0 = us, 1 = them
    card: str                      # catalogue name ("MiniPekka"), never the OCR alias
    tx: float                      # tiles, 0..18
    ty: float                      # tiles, 0..32, sim frame (low y = our side)
    hp: float | None               # None when unknown (live: always None for enemies)
    max_hp: float | None
    flying: bool | None            # None when the detector cannot tell
    level: int | None              # None on device until the collection pass lands

@dataclass(frozen=True)
class Obs:
    tick: int                      # 20 Hz
    overtime: bool
    my_elixir: float               # 0..10, ±0.5 on device
    my_hand: tuple[str, ...]       # 4 slots, slot order matters (engine deploys by slot index)
    my_next: str | None            # the 5th card; None on device (not read today)
    my_tower_hp: tuple[float, float, float]     # king, left, right
    foe_tower_hp: tuple[float, float, float]
    units: tuple[UnitObs, ...]     # <= MAX_UNITS
    # --- hidden information: belief-filled, never invented ---
    foe_elixir: float | None       # None = unknown; belief.py fills an estimate
    foe_hand: tuple[str, ...] | None
    foe_deck_seen: tuple[str, ...] # cards observed played (public information)
    source: str                    # "sim" | "live"
    quality: dict = field(default_factory=dict)   # per-field confidence, see 2.4
```

`quality` carries what the device knows about its own reliability, e.g.
`{"elixir": 0.9, "units": 0.6, "tower_hp": 0.8, "foe_elixir": 0.0}`. A net trained with quality in the
input learns to distrust weak fields; a rule policy cannot.

### 2.2 The action

```python
@dataclass(frozen=True)
class Action:
    slot: int          # hand slot 0..3 — the engine wants the SLOT, not the card id
    tx: float
    ty: float
    # NOOP is Action(slot=-1, tx=0, ty=0)
```

Factoring card choice from placement (two heads) is what makes step 5 work: `distill.py` already showed
98.9% card agreement with a 4.6-tile placement error, so the card head is easy and the placement head is
the whole problem.

### 2.3 The Env protocol

```python
class Env:
    def reset(self, seed: int) -> Obs: ...
    def observe(self) -> Obs: ...
    def legal_actions(self) -> list[Action]: ...        # masked action space
    def step(self, a: Action | None) -> tuple[Obs, float, bool, dict]: ...
```

`legal_actions()` is the single source of deploy legality. It must return **empty for cards that are
unaffordable** and must respect `check_deploy(...) == 0` semantics (0 means OK — not a boolean; river band
= 6, opponent half = 8). Both envs call the same helper, so the sim cannot drift from the device the way the
score did in v6.8.0.

Reward is *not* part of step 1. Step 1 ships `info` containing the raw quantities the reward will be built
from (`tower_dealt`, `tower_lost`, `elixir_spent`, `crowns`), so step 6 can shape without re-instrumenting.

### 2.4 `sim_env` — what it must guarantee

- Wraps `simlab/sim.py::Sim` unchanged; adds `observe()` that maps `Sim.state()` → `Obs`.
- **Mirrors the live unknowns.** This is the non-obvious half. A `sim_env` that always reports perfect HP
  and a known opponent hand trains a policy that dies on device. Add `degrade=` modes:
  - `degrade="none"` — full information (research use)
  - `degrade="live"` — the exact mask the device produces today: unit `hp=None`, `flying=None`,
    `foe_elixir=None`, `foe_hand=None`, unit positions jittered by the measured detector error
  - `degrade="live+dropout"` — plus dropping detections at the measured miss rate
  The dropout/miss rates come from `STATUS.md` §3.1 (0–1 enemy units detected on frames containing three)
  and from re-measuring on the frames in `runs/`. If a policy trained under `degrade="none"` fails under
  `degrade="live"`, that is the v6.4.0 failure reproduced deliberately instead of discovered on the ladder.
- Sets `command_delay_ticks` **before** `reset()` (the documented trap; `sim.py` already gets this right —
  do not regress it).
- Vectorised: `SimVec(n)` holds N worker processes, each with its own `Battle` + `Roller`. Rollout budget
  becomes the unit of work, not wall-clock.

### 2.5 `live_env` — what it must guarantee

- Consumes `Senses.read()` output (`autoplay/senses.py:146`) plus `onnx_units.enemy_units()` and produces
  the same `Obs`. Screen pixels → tiles through **one** converter; today there are two
  (`cell_planner.to_sim` flips y, `live_state` takes tiles already) and the flip is a documented
  live-match loss (0–14,667). Move it into `cr/contract.py` as `screen_to_tile` / `tile_to_screen`, and
  delete both copies.
- **Never fabricates.** Where `cell_planner.refine()` currently passes `hp=None` and then lets RoyaleSim
  assume full HP, `Obs` says `hp=None` and `quality["units"]` reflects it. Where it hardcodes
  `[4824, 3052, 3052]`, read `tower_max_hp` from the catalogue for the card levels we actually own.
- Alias normalisation (`Archers`→`Archer`, `Mini P.E.K.K.A`→`MiniPekka`) moves out of `live_state.ALIASES`
  into the contract, because a policy that keys on card names must never see two spellings.
- Read-only: `live_env` observes and computes legal actions but does **not** touch. `autoplay/runner.py`
  keeps ownership of touch injection and the `--attended` guard.

### 2.6 Migration status

| component | step-1 status | later target |
|---|---|---|
| `autoplay/engine.py::decide(state, strategy)` | unchanged live path | `cr/policy/rules.py::act(obs) -> Action`, kept as a league opponent |
| `autoplay/cell_planner.py::refine` | uses the shared tile conversion and score | `cr/policy/search.py::best_cell(obs, action)` |
| `autoplay/live_state.py::build` | unchanged compatibility path; aliases come from the contract | `cr/env/sim_env.py` snapshot builder |
| `cell_planner.to_sim` / `to_screen` | delegates to `cr/contract.py` | remove once no caller needs the shim |
| `simlab/runner.py::View` | unchanged experiment API | `cr/env/sim_env.py::observe()` |
| `simlab/search_core.py` | unchanged shared score | reused by deterministic search |

`strategies/*.json` and `engine.py`'s threshold cascade survive untouched for the duration of step 1. The
live bot must keep running on the old path while the new one is built, or step 1 cannot be validated.

### 2.7 Acceptance tests for step 1

Each is a script in `tools/`, runnable without the tablet.

1. **Round-trip.** `screen_to_tile(tile_to_screen(t)) == t` within 1e-6 for a 18×32 grid sweep.
2. **Schema parity.** For 200 sim states, `sim_env.observe()` and a `live_env` fed the equivalent
   `Senses` dict produce equal `Obs` field-by-field under `degrade="live"` — same unit count, same card
   names, same unknown flags. This is the test that would have caught the v6.8.0 drift.
3. **Legality parity.** `legal_actions()` ⊆ the set `check_deploy` accepts, verified against the engine for
   1,000 random (slot, tile) pairs; and every action the search planner has ever chosen is in
   `legal_actions()`.
4. **No fabrication.** Assert that under `degrade="live"` every enemy unit has `hp is None`, `foe_elixir is
   None`, `foe_hand is None` — i.e. the snapshot cannot silently regain full information.
5. **Determinism.** Same seed, same action sequence → byte-identical `Obs` trace.
6. **Old path intact.** `CRA_SEARCH_CELLS=0 python -m autoplay --version v6.3 --matches 1 --attended` behaves as
   before; the three `runs/` series logs remain reproducible.

Implemented in `tools/test_contract.py` and exercised by `pytest tests/test_contract.py`. On 2026-12-07:
tests 1-5 passed offline, and test 6 passed its import/legality checks plus the full 34-test suite. A read-only
device smoke test verified that lobby/deck/card-detail frames are rejected without publishing phantom hands. A
real in-battle smoke run is still required before claiming full old-path runtime equivalence.

### 2.8 Kill conditions for step 1

- Parity test 2 cannot be made to pass without changing `senses.py`'s output shape → stop and do W2
  (adopt BuildABot's perception) first; a contract over a detector that reports 0–1 units on busy frames is
  not worth building on.
- Step 1 takes more than ~4 days → the scope is wrong. It is a type definition and two adapters.

---

## 3. Steps 2–6, briefly

### Step 2 — league + ELO
Opponent pool: frozen rule checkpoints (`strategies/v*.json`), archetype decks (`simlab/archetypes.py`),
replay-scripted humans (`simlab/replay_opponents.py`, kept **only** for the damage-conceded metric it is
honest about), and later our own net checkpoints. Paired matches with side swap, Wilson 95% CI, promotion
requires the interval to exclude the incumbent's point estimate — the rule `README.md` already states.
ELO over the pool so a single "reference" bot stops being the yardstick.
*Accept:* a deliberately weakened policy ranks below its parent. *Kill:* ELO order is unstable across seeds
at N=200 → raise N before trusting any promotion.

Implemented in `cr/league/`:

- `runner.py` runs paired matches with the candidate on both sides and the same seed for each pair.
- `elo.py` provides ELO updates, Wilson intervals, and the promotion rule (`CI lower bound > incumbent`).
- `opponents.py` exposes cycle, reference, archetype, and negative-control factories.
- `tools/test_league.py` verifies the weakened no-op control ranks below the cycle policy and that aggregate
  ELO changes balance across the pair.

On 2026-12-07 the acceptance run passed: 12 paired games ranked `cycle` 1108 vs `noop` 892. Promotion tests
also rejected overlapping and small-N results.

### Step 3 — belief state
Opponent elixir from their public plays + the regen rate (1 elixir / 2.8 s, already in `runner.py`).
Hand cycle from the 8-card cycle rule: the hand is determined by what has been played, given the deck set.
`Obs.foe_elixir` / `foe_hand` become estimates with `quality` scores instead of `None`.
*Accept:* elixir estimate within ±1.0 of truth on 200 sim matches under `degrade="live"`. *Kill:* worse than
a constant 5.0 → the estimate is not usable and search keeps the flat prior.

Implemented in `cr/belief.py`. It updates from public plays, regeneration, and elixir multipliers, tracks seen
cards, and exposes the last-four-play hand constraint without inventing an opening hand.

Acceptance on 2026-12-07: **worst error 0.001 elixir across 200 matches / 160,000 samples**. The hand remains
explicitly unknown until a future sampler can infer it; `Obs.quality` preserves that distinction.

Step 4 remains research: reactive archetype opponents already exist in `simlab/opponents.py`, but determinized
search still needs a builder that materialises each sampled opponent hand into the snapshot and a rollout loop
that periodically lets that opponent policy act. The current `search_core.score_play()` only rolls an empty board
after our candidate, so it cannot measure hidden-hand uncertainty yet.

### Step 4 — search over determinized states
For each candidate action, sample K completions of the hidden state from the belief, roll each forward,
score the mean. This is `PLAN-v2.md` W4 finally done, and it is what should turn the offline/live gap
around. Reuse `search_core.score_play` unchanged; the change is the loop around it.
*Accept:* beats the current 1-ply planner in the league at N=200 under `degrade="live"`, and — the real
test — its ranking of candidates correlates between `degrade="none"` and `degrade="live"`. *Kill:*
degraded-mode ranking disagrees → perception, not search, is the binding constraint; go back to W2.

### Step 5 — distill the search teacher
`cr/policy/net.py`: card head (4-way + NOOP, masked) and placement head (softmax over legal tiles, not a
regression — the measured fix for the 4.6-tile error). Train on search decisions from step 4 under
`degrade="live"`. Inference <5 ms.
*Accept:* ≥95% card agreement with the teacher **and** win rate within the teacher's CI in the league.
*Kill:* placement head cannot beat "role depth × weak lane" (`cell_planner.ROLE_Y`) → keep the heuristic
placement and use the net only for card choice.

### Step 6 — RL fine-tune
PPO or policy-gradient on self-play, league-judged, with shaped reward proposed by the LLM critic and
approved per term in the league. Candidate terms: tower-HP delta per decision, elixir efficiency,
survivability of deployed troops (the term `search_core` already has), terminal win. Never tuned live.
*Accept:* beats the step-5 student by a CI-excluding margin in the league. *Kill:* no improvement after
three reward variants → stop; the deck (H2) is the constraint, as five experiments already suggest.

---

## 4. Order of work and what stops

**Do, in order:** ~~step 1~~ → ~~step 2~~ → ~~H4 collection reconciliation~~ → ~~step 3~~ → step 4 → step 5
→ step 6. Deck (H2) runs in parallel now that levels are readable; it gates step 6.

**Stop:**
- Threshold tuning in the rule cascade. `CONCLUSION-2026-12-03.md`: v6.7 2W/5L, v6.6 1W/12L, v6.5 6W/14L.
- Live series as evidence for policy changes: 15–25 matches/hour cannot resolve 10 pp.
- `llm_policy` as a player.
- Any new live strategy version before step 2 exists; a version is currently promoted on the ladder when
  the league cannot rank it.

**Unchanged:** the ToS position. `python -m autoplay` keeps refusing without `--attended`, there is no
unattended entry point, and nothing in v3 needs one — the whole training loop is offline.

---

## 5. Repo hygiene (do alongside step 1)

- `~/repos/clash-royale-autoplay` (GitHub `elcfilmhk`) is at v5.0 with **no `simlab/` and no `docs/`**;
  `~/projects/clash-royale-autoplay` is the real tree. Pick one, make it the remote, push the lab.
- `.venv/` lives inside the repo — move it out or ignore it explicitly.
- `runs/` keeps `results.jsonl` and the series logs. Recordings and per-match screenshots are ignored by #6; archive older assets if needed.
- `docs/STATUS.md` is the single state page; `NEXT-STEPS.md` and this file must not contradict it. When
  step 1 lands, add its acceptance results there rather than in a new status doc.
