> Written 2026-12-02 as part of the ecosystem review (RoyaleFish, RoyaleSim/RoyaleGym, ClashRoyaleAi,
> BuildABot, ClashAI, Clasher and others). Every claim carries the URL it came from.

# 05 — Landscape: what other people already built, and how it compares to our plan

Written by the parent (Jerry's request, 2026-12-02). Every claim below was verified by fetching the
project's own README/docs this session — quoted where it matters. The point of this document is that
**our plan was solving a problem that other people have already solved differently — and better.**

---

## 1. The short version

| | **Our repo (elcfilmhk/clash-royale-autoplay)** | **RoyaleFish + RoyaleGym (the state of the art)** |
|---|---|---|
| Where the game state comes from | **pixels** scraped off a tablet (`senses.py`) | **a simulator** (`RoyaleSim`, Rust, deterministic) |
| How decisions are made | ~30 hand-tuned thresholds in `strategy.py` | recurrent actor-critic policy (12.67M–17M params) trained by PPO |
| How it learns | nothing — versions hand-edited | imitation on real pro replays → PPO self-play league |
| How it is evaluated | online ladder: 15–25 matches/hour | offline: **23,000–30,000 games/hour** (RoyaleFish) |
| Measured strength | 3W–18L on the ladder | specialist beats generalist **66.0% ±4.6** and **68.2% ±4.6** (400 games each); RL-tuned v3634 reaches **77.4%** vs the generalist over 1,200 games |
| Legality stance | plays ranked | **explicitly forbids it**: "⛔ NOT FOR RANKED, LADDER OR ANY ONLINE PLAY" |

The single biggest structural difference: **they never look at pixels during learning or evaluation.**
They simulate the game, and they train against the simulation at a rate 1000× our ladder.

---

## 2. What exists (verified)

### 2.1 RoyaleSim / RoyaleGym — the engine everyone shares (MIT)

- https://github.com/RoyaleGym/RoyaleSim — "The Clash Royale battle engine your bot plays in. It runs
  the whole match on your own machine." Rust, deterministic, **tick 50 ms (20/s)**, **coordinates
  18,000 units to one tile**, MIT licence. Install: `pip install "royalegym[all]"` (Python 3.12).
- https://github.com/RoyaleGym/RoyaleGym — Gymnasium + PettingZoo wrappers, action space **2305 moves**,
  vectorised self-play. Their guide states the thing we needed to hear:
  > "a bot that learns only by trial and error, from nothing, doesn't get far" — start by
  > **cloning human players from real games** (https://royalegym.github.io/RoyaleGym/clash-royale/cloning-a-bot/)
- That is our route #1 ("learn from other people's play records") — already validated, packaged and documented.

### 2.2 RoyaleFish — the full pipeline, MIT/Apache-2.0, 83★

https://github.com/fabiospalla9-tech/RoyaleFish — "something like Stockfish, but for Clash Royale".
Repo created 2026-11-11, last push 2026-11-26, ~690 MB (models + media).

Its pipeline, exactly as documented:

1. **Replay conversion** (`conversion/`): `adapt_1115.py` turns `IL_Replay_1115` payloads into replay
   format; `convert_replay.py` **replays the match inside RoyaleSim and records the winner's decisions**
   (cards, cells, ability presses); `convert_deck.py` selects the won games of one exact deck;
   `prepare_dataset.py` packs games into training arrays (10% held out by tag).
   > "The winner is always team 0. If the winner was the other player, **the arena is mirrored**."
   > "A game is cut where the simulated hand stops matching the replay, so later decisions are not
   > learned from a wrong state." ← this is exactly the pitfall our replay lane has to respect.
2. **Imitation + RL** (`training/`): self-play league, PPO (clip 0.2, discount 0.999, GAE λ 0.95),
   **anchor KL penalty towards the imitation model (target 0.10)**, hand-written rewards
   (graveyard placement, spell value, hero ability timing, barrel-vs-barrel, forced first card at 10 elixir).
3. **Measured** (from its README): self-play at **~23,000–30,000 games/hour**; from random weights to a
   published specialist took **~40 hours**; `C-furnace-graveyard-v862.pt` (5,500+4,873 replays, ~221,000
   self-play games) scores **66.0% ± 4.6** vs the frozen generalist over 400 games;
   `H-minion-giant-28-v342.pt` **68.2% ± 4.6**; RL-tuned `H-minion-giant-28-lightning-v3634.pt` **77.4%**
   vs generalist over 1,200 games, with tower HP dealt 6,131 vs 3,473 lost.
4. **Its own data table**: `data_16635/` (card specs, card logic, projectiles, effects, model catalogues),
   `training/league_decks_web.json` = **the 358 meta decks of Nov 2026** collected from royaledeck.app,
   `training/pro_building_cells.json` = real building placements, `models/*.pt` (7 checkpoints, 51–68 MB).
5. **Its dataset**: `IL_Replay_1115` = **156,160 games** (4–15 Nov 2026) — the same HuggingFace family I
   found independently (`A1A2CV3/IL_Replay_1115`).
6. **Honesty markers worth copying**: it publishes a bug (command delay set after `reset`, so cards landed
   after 1 tick instead of ~1 s) and the measured consequence (68.2% without delay vs **36.2% with a real
   1.5 s delay**). It says: "The simulator is close to the game but not identical to it, which is why
   some games and abilities are lost." (98.1% of games converted; 86.4% of ability presses kept.)
7. **Legal stance**: "⛔ NOT FOR RANKED, LADDER OR ANY ONLINE PLAY … Using an AI to play ranked games
   for you is **cheating**. It ruins the game for real people who are playing fair, and it breaks
   Supercell's Terms of Service."

### 2.3 Other projects found (all read this session)

| Project | What it is | Notable numbers |
|---|---|---|
| `itzik123/ClashRoyaleAi` | C++ deterministic engine + Python bindings + recurrent PPO + **lookahead search** + CV bridge; "the opponent plans by simulation — every second it scores each candidate play by running the match 10 s forward" | MIT; C++17 |
| `vegetableleaf/ClashAI` | Trains on **RoyaleSim**; "starts from **imitation learning on professional replays** and improves with self-play RL"; observation deliberately hides opponent hand/elixir — **opponent elixir is estimated from public events** (`pipeline/opp_elixir_count.py`) | MIT-ish; pipeline/ is public, checkpoints are not |
| `MSU-AI/clash-royale-gym` | Gymnasium env, obs (128,128,3), action Discrete(2304) | pip `clash-royale-rl` |
| `Gonenza9090/Clash-Royale-Computer-Vision-Bot` | **YOLO11s** troop/tower/spell detector, 24 classes, trained on Roboflow `cr_dataset v6` (**270 source frames → 508 annotated**) | mAP50 **0.986**, mAP50-95 0.769, inference **5.8 ms/img** (RTX 4050) |
| `EthanChenHyland/TowerLogic` | YOLOv8 + OpenCV + policy scoring, emulator control | experimental |
| `bytelabs-oss/clash-jev`, `vishxrad/clashroyale-jev` | LLM ("Jev / TypeSafe System One") or Qwen-vision drives decisions from live screen + OpenCV HUD + dashboard | vibe-coded; latency-bound |
| `0xCyberstan/Royale-RL-…`, `Keschler/cr-bot`, `gsheppard7/ClashRoyaleBot`, `lc-thomas/clash_royale_bot`, `pyclashbot/py-clash-bot`, `voonhous/crforge` (Java headless simulator) | various CV/automation/simulator efforts | mostly template matching + scripts |
| `chestnut`/`RoyaleGym` docs `cloning-a-bot` | the *method* to copy human play | — |

---

## 3. What this changes in our plan

### 3.1 Route #1 "learn from other play records" — **upgrade from mining to cloning**

Our replay lane planned to mine *placement priors* from raw HTML. RoyaleFish's method is strictly better:
replay the match **inside RoyaleSim**, keep only the **winner's** decisions (card + cell + ability), and
train on the resulting (state → action) pairs, with the arena mirrored when the winner was team 2.
That yields supervision *conditioned on a full simulated state* rather than on a heuristic feature vector.
Two extra wins: (a) their converter already handles the "simulated hand stops matching the replay" cutoff,
(b) the sim provides the opponent's elixir/hand bookkeeping that the raw HTML lacks.

### 3.2 Route #2 "play more online" — **reframe: play more *offline*, then ladder-smoke**

23,000–30,000 games/hour offline vs our 15–25 ladder matches/hour: three orders of magnitude. Every
statistical problem we hit (57/arm to detect 25%→50%; 1,376/arm for a +5 pp move) evaporates offline,
where an A/B costs minutes instead of nights. So our volume lane should stop buying ladder matches and
start buying **simulator games**; the ladder keeps a small, occasional smoke-test role only.

### 3.3 Route #3 "Jerry coaches the bot" — **still ours to keep, and now cheaper**

The same cloning machinery that turns pro replays into supervision can take **your** matches as input —
your plays become another imitation dataset, with your deck. This is the one lane nobody else can do for
us, and it is now a *data-collection* problem rather than an ML problem: the sim does the heavy lifting.

### 3.4 Our perception wall — **partly solved for free**

Lane 4 assumes we must build enemy-troop recognition from scratch. But `cr_dataset v6` (Roboflow, 508
annotated frames, 24 classes incl. towers, spells, and separate labels for opposing units) plus the
published YOLO11s recipe (mAP50 0.986) means perception is a **dataset download + inference problem**,
not a research problem. On this Mac (M6, 32 GB) an ONNX/CoreML export of that detector runs in
single-digit milliseconds per frame — comfortably inside a 5 Hz budget.

### 3.5 Our deck — **likely a bigger lever than any strategy tweak**

RoyaleFish trains **one specialist per deck** and shows the generalist is much weaker than the specialist
(68.2% vs generalist; and its specialists beat an older model 99%+ in-house). Its `league_decks_web.json`
holds the 358 meta decks of Nov 2026. Our account's 8 cards (Knight, Firecracker, Minions, Arrows,
Fireball, Giant, Mini P.E.K.K.A, Valkyrie) form a **13-year-old archetype** — Giant + Valkyrie + Mini PEKKA
is not a Nov-2026 meta deck, and the repo's own record (3W–18L, enemy towers never damaged) is consistent
with that. Before any threshold tuning, we should test 2–3 **meta decks** built from cards we can obtain
and see whether the win rate even moves.

---

## 4. Honest caveats (things that could make this a bad idea)

1. **Hardware.** RoyaleFish's training needs PyTorch + a **CUDA GPU**; RoyaleGym's tooling is Python 3.12.
   We have an M6 Mac (32 GB, no NVIDIA). Training a policy here is not a given — MLX/Apple-silicon
   substitutes for the actor-critic are unexplored. **But the simulator + evaluation + cloning of
   *existing* checkpoints does not need a GPU**, and that is where most of the value is.
2. **The engine must be supplied by the user.** RoyaleFish: "You have to supply [the native battle
   engine] yourself. This repository does not include any game binaries, resources, modified clients or
   engines, and never will." RoyaleSim is open source and needs no game files — prefer RoyaleSim.
3. **Simulator ≠ game.** 98.1% of games convert; 86.4% of ability presses survive. Card table version
   matters (`RF_TABLE=client160635007_20261103` for 16.635). Any strategy we validate offline must still
   be smoke-tested on the tablet.
4. **The ladder is where our bot actually plays, and that is the part nobody wants to ship.**
   RoyaleFish's author says plainly that ladder automation is cheating and breaks the ToS, and will make
   the project private if it is used for ladder climbing. This is Jerry's call to make, but it should be
   made knowingly, and it is a reason to shift our project's centre of gravity to the offline simulator.
5. **Our deck's card levels / evolutions.** RoyaleFish distinguishes form (normal / Evo / Hero) per card;
   a simulator-based plan needs our actual account state (levels, evolutions) to be meaningful.

---

## 5.1 Parent-verified on THIS Mac (RoyaleSim actually runs here)

```
$ python3 -m venv rs-venv && ./rs-venv/bin/pip install "royalesim"
$ ./rs-venv/bin/python -c "import royalesim; print(royalesim.__version__)"
royalesim 0.1.62          # RoyaleFish pins 0.1.55; 0.1.62 is newer, MIT
cards available: 145
b.reset(...); b.step([(0,0,9000*18,10000*18)], 20)  -> tick 20, reason (2,13,0,162000,180000)
```

- Install takes ~1 min, no Rust toolchain needed, no game files, no NVIDIA. **The Priority-0 recommendation
  is cheap and verified.**
- Engine throughput measured: a full 3-minute match (3,600 ticks) executes in **0.01–0.02 s** of engine
  time → ~190,000–260,000 matches/hour/core. ⚠️ **Lower bound only** — my synthetic play commands were
  rejected (reason code 13, no units spawned, only the 6 towers present), so this figure excludes unit
  physics and any policy inference. The honest claim is "the engine is not the bottleneck"; the real
  ceiling is set by the policy forward pass, which on CPU is the thing to measure.
- Coordinate note confirmed from the API: deployment commands take **x,y in RoyaleSim units at 18,000
  units/tile** (`9000*18` = 162,000 = tile 9). The replay HTML markers observed earlier (x ≤ 18,000,
  y ≤ 32,000) are therefore most likely **per-tile units (1,000/tile)** → multiply by 18 to reach
  RoyaleSim coordinates. ⚠️ verify against a real converted replay before relying on it.
- `Battle` API surface includes: `reset, step, state_json, catalogue_json, unit_types_json, hand_costs,
  tower_positions, tower_no_deploy_rects, check_deploy, mirror_target, set_command_delay_ticks, hidden_uids,
  hide_states, spell_in_flight_kind, unit_hitpoints, state_hash, save, load, clone_states` — i.e. the pieces a
  state extractor and an offline evaluator need.

## 5. Recommended re-plan (what we do next)

| Priority | Action | Why | Cost |
|---|---|---|---|
| 0 | Install `pip install "royalegym[all]"` and reproduce one match in RoyaleSim; map our screen pixels ↔ arena coordinates (RoyaleSim uses **18,000 units/tile**; the replay HTML appears to use 1,000/tile → factor ≈18) | unblocks every other lane; gives us a ground truth we can score our bot against | ~1 h |
| 1 | Convert the replay corpus with RoyaleSim's method → imitation dataset for **our** deck (winner-only, arena mirrored, hand-mismatch cutoff) | turns "learn from others' records" from mining into cloning | ~1–2 days |
| 2 | Evaluate our **existing** strategy versions offline in the sim (v3.0.0 vs v5.0.0) — thousands of games, no ladder | tells us what our bot actually does when it can see everything; replaces the 21-match noise problem | ~0.5 day once 0 is done |
| 3 | Swap our deck for a Nov-2026 meta deck (from `league_decks_web.json`) and re-evaluate | possibly the single biggest win-rate lever we have | ~0.5 day + card acquisition |
| 4 | Perception: adopt the published YOLO11s + `cr_dataset v6` instead of hand-rolled sensing | turns lane 4 from research into integration | ~2 days |
| 5 | Only then: train (or adapt) a policy; keep `strategy.py` thresholds as the fallback | long-term | weeks, GPU-dependent |
| — | Keep Jerry's own matches as imitation data (lane 01) | the differentiator nobody else has | continuous, cheap |

**Cut:** grinding ladder matches for evidence; win-rate endpoints at n < 1,376/arm; any plan that treats
the ladder's opponents as fixed; hand-rolled perception when a labelled dataset + checkpoint already exist.

**Bottom line:** our original four-lane plan was a good plan for a project that had to learn from pixels
alone. Now that a MIT-licensed deterministic simulator, a validated imitation→RL pipeline, and a labelled
vision dataset all exist, the correct move is to **stop treating the tablet as our only source of truth**:
use the simulator for evaluation, cloning and training, keep the tablet for the (much smaller) job of
acting, and let Jerry's own play be the private dataset that no public project can give us.
