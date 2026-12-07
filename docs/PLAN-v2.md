# PLAN v2 — 2026-12-02 — after the first day of simulator evidence

Supersedes the four-lane plan in `scratch`. This version is written **after** running the experiments: several
assumptions in v1 were wrong, and the evidence changed the order of work.

## 1. What we now know (measured, not assumed)

| # | Finding | Evidence |
|---|---|---|
| 1 | A deterministic simulator runs here at **~5.9 matches/s** single-core (~21k matches/hour) vs **15–25 matches/hour** on the tablet | `simlab/runner.py`, this repo |
| 2 | **The repo's own rule cascade collapses to "cycle the cheapest troop".** Over 200 matches it logged 25,066 cycle/idle decisions and **zero** defence, spell, counterpush or push decisions | `simlab/exp4_repo_rules.py`, arm R0 |
| 3 | **Playing the Giant consistently costs ~20–28 pp of win rate** with this deck (0–1.4/M → 3.3–5.6/M) | arms R2, P1, P2 at N=120–200 |
| 4 | Pure **cycle-only** is the strongest policy measured: **60–73%** vs the same reference, depending on latency | arms R5 (N=80/200/120) |
| 5 | **Latency matters and I had it wrong**: `set_command_delay_ticks()` after `reset()` is silently ignored (RoyaleFish documents the same trap). With a real 1.5 s delay the ordering holds and gaps widen: cycle 73.3 / supported push 61.7 / hold+push 55.8 / repo 50.8 | §7 of the results doc |
| 6 | Two local LLMs (A3B 35B-MoE at 0.58 s/decision, 9B at 2.3 s) produce **valid JSON 100% of the time and lose 0–7** to a 200-line rule bot | `simlab/exp3_llm.py` |
| 7 | Distilling the rule teacher into decision trees gives **98.9% card agreement** but only **25%** win rate — the placement head is the weak part (cell MAE 4.6 tiles) | `simlab/distill.py` |
| 8 | In 5,000 real battles (347k plays), **spells cast forward win 10–15 pp more** than spells cast defensively — and `engine.py` explicitly refuses to cast on the enemy side (`if cy < 480: continue`) | `docs/experiments` §6 |

## 2. What this means

The project's bottleneck is **not perception and not model intelligence** — it is that the deck's win condition
(the Giant) is a liability, and the strategy has four rules that can never fire. Adding a better brain (bigger
LLM, vision model, RL policy) to a policy that is net-negative makes it lose more slowly.

## 3. Revised workstreams

### W0 — Simulator bench ✅ DONE
`simlab/` — wrapper, match runner, policy interface, side-swapped paired evaluation, per-decision event logs.
Verified engine facts: 18,000 units/tile; 18×32 arena; deploy command takes the **hand-slot index**, not the
card id; `check_deploy` returns **0 = OK**; a tied regulation match keeps `game_over=False` (must play OT);
command delay must be set **before** `reset()`.

### W1 — Offline evaluation of existing strategies ✅ DONE (first pass)
Seven strategy versions and the repo cascade evaluated at 200 paired matches each. Result: the repo's rules
lose to a two-line baseline. Rerun after any policy change; it costs minutes.

### W2 — Perception: adopt, don't build ⬅ NEXT
`Pbatch/ClashRoyaleBuildABot` (MIT, 403★, pushed 2026-11-29) already ships what W3/W4 of v1 planned to build:
- OpenVINO **tile model** (`units_tiles.xml`) scoring every unit × side on the 18×32 grid
- **`unit_tracker.py`** — Hungarian matching, velocity, side votes, score smoothing, dropout tolerance
- **`opponent_deck.py`** — infers the opponent's cards from their deploys (spell-blind, set-cover completion)
- **`plays.py`** — legal-tile enumeration (own half minus tower footprints, plus enemy half behind fallen towers)
- **`api/mcp.py`** + `bot.policy: external` — an MCP server (`get_meta/get_actions/get_state/play`) built for
  an agent to drive the bot

Plan: run BuildABot on our device/screenshots, keep `autoplay/engine.py` as a policy, and stop maintaining
`senses.py` bar-width heuristics. Acceptance: its state on 100 of our frames matches our recorded state on
units/towers/elixir ≥95% of the time; state latency ≤0.5 s.

### W3 — Strategy: 1-ply exhaustive search over card×tile ⬅ NEXT
External evidence (itzik123/ClashRoyaleAi, `docs/RESEARCH.md`): **1-ply lookahead search added +0.319 win rate**
(0.625→0.944, 160 paired matches, p=5.6e-12) against a heuristic opponent; distilling search back into the
policy added only +0.045. So: enumerate affordable card × legal tile (≤32 candidates in practice), roll each
forward in RoyaleSim ~2–4 s, score by tower HP delta + elixir, play the best. This replaces the threshold cascade
but keeps the versioned-strategy JSON as the *scoring weights*.
Acceptance: beats cycle-only over 200 paired matches at 1.5 s delay, with a bootstrap CI excluding 0.

### W4 — Hidden information: public-information sampling
The opponent's hand/elixir is hidden. Clasher (samdickson22/clash-simulator) reconstructs both from public
history and **samples** completions — their public search player scores 0.901 [0.885, 0.916] on a fixed pool.
Implement: keep a card-count model of their cycle (BuildABot's `opponent_deck` gives the card set), sample N
possible hands/elixir, evaluate the candidate with the average over samples.

### W5 — Deck (highest expected value, unchanged from v1) ⬅ BLOCKED ON DECISION
Five independent experiments say the Giant plan is negative. Before spending more on strategy, test 2–3
Nov-2026 meta decks with the *same* policy in the simulator — decks from RoyaleFish's
`training/league_decks_web.json` (358 meta decks). Acceptance: a deck that beats this deck's cycle-only baseline
by ≥10 pp at 200 paired matches.

### W6 — Replays → priors (partial, cheap)
5,000 battles / 347k plays parsed: per-card placement distributions, tempo (first play 10.8 s, 33 plays/match),
lane split (49/14/37), and the forward-spell gradient. Use for (a) placement priors for the distilled student,
(b) opponent-deck priors, (c) deck selection. Full state→action conversion needs the RoyaleFish method
(replay inside the simulator, keep the winner's decisions) — defer until W5 picks a deck.

### W7 — LLM: proposer, not player
Both local models lose badly as policies. Keep them for: (a) proposing candidate plays over BuildABot's
`get_actions` (MCP), (b) offline match review ("which single rule change would have prevented this loss"),
(c) generating curriculum text. Never in the 1–2 Hz control loop.

## 4. Decision gates (still open)

- **A — legality**: keep the ladder bot, pivot to an offline study bot, or both (recommended: both; the ladder
  path stays as `autoplay/`, the lab lives in `simlab/`). RoyaleFish's author states ladder use is cheating and
  breaks the ToS; that call is the owner's.
- **C — deck**: may we change the deck? W5 is blocked until this is answered.
- **D — ambition**: search-only (no GPU, this Mac) vs imitation-only vs full PPO (needs CUDA).

## 5. Next four experiments, in order

1. BuildABot perception swap (W2) — 2–3 days, no GPU.
2. 1-ply search in `simlab` (W3) — 1 day; compare vs cycle-only at 1.5 s delay.
3. Meta-deck A/B (W5) — 0.5 day once a deck is chosen.
4. Public-information sampling (W4) — 1–2 days.

## 6. What we deliberately do NOT do

- Tune the four dead rules one threshold at a time (they never fire — proven by branch counters).
- Grind ladder matches for evidence (15–25/hour; a +10 pp change needs 356 matches/arm).
- Use a language model as the live policy (0–7 against a rule bot, 0.58–2.3 s/decision).
- Build our own unit detector when an MIT-licensed one with a tracker exists.
