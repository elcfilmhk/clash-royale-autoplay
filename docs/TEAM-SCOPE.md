# TEAM-SCOPE — does the bot need a 100 % hand reader?

**Status:** analysis only, 2026-12-13. No bot code was changed; every number below is reproduced from
`~/.hermes/cra/daily/*.out` and `/tmp/cra-daily/runs/results.jsonl` (commands in §6).

---

## 0. Answer

**No. "100 % reader" is the wrong goal, and it is not achievable on this recording anyway** (`docs/LABEL-PLAN.md` §6
proves 7 of 8 cards cannot be named from any recorded signal). The bot needs one thing from the hand reader:
*never act on a label it cannot verify*. That is a much cheaper target than 100 % identity, and the decision path
already spends most of its time not needing identity at all.

Three findings drive the recommendation:

1. **51.2 % of decisions never use a card name.** They pick the *cheapest affordable slot* (CYCLE, OPENING,
   LOW-CONF CYCLE, DEFEND LOW-CONF). Identity cannot hurt them except through one leak: cost is derived from the
   name (§2.1).
2. **Of the 48.8 % that do name a card, almost all need only a *cost class*, not an identity.** With this deck
   (`2:2:3:3:4:4:4:5`) cost resolves 7 of 8 cards to a role: cost 5 = the Giant (the win condition), cost 3 = a
   3-elixir troop, cost 2 = a cheap cycle troop. The single irreducibly identity-dependent question is
   **"is this cost-4 slot the Fireball or a troop?"** — 92 decisions (1.7 %) plus the `never cycle a spell` guard,
   worth ~1.3 wasted spells per match (measured, `autoplay/engine.py:137-139`).
3. **Win rate tracks how many plays get executed, not how well the hand is read.** Banded on the 938 recorded
   matches: ≤14 deploys → **6 % wins**, 15–24 → **31 %**, 25–34 → **46 %**, 35+ → **56 %**. The project's own
   record says the same thing from the other side: the 2026-12-08 decoder rebuild cut low-confidence decisions
   from 94 % to 17–29 % and **the win rate did not move** (`docs/STATUS.md`, checkpoint 2026-12-08). (That metric
   is itself partly an affordability statistic — `docs/BLOCK-55-review-hand-identity.md` — but the conclusion holds
   either way: legibility improved substantially and wins did not follow.)

The cheapest win-rate lever is therefore to make a wrong label *harmless* (cost-gated identity + per-slot
confidence gate), not to make the label right.

---

## 1. Does the bot need all four cards identified?

### 1.1 The decision path, in code

`Runner.play_match` takes one frame, calls `engine.decide(st, strategy)` (`autoplay/runner.py:1275`) and hands the
returned `{card, target, reason}` straight to `deploy()` (`runner.py:1311`). `deploy()` taps `card["slot"]`
(`runner.py:1005-1007`) — **the tap is by slot, and the slot comes from the reader's name→slot assignment**
(`autoplay/senses.py:136-163`, `cards_hist.assign`). So the strategy always taps "the slot it named"; whether that
slot holds that card is entirely the reader's problem.

`engine._decide()` is a linear rule chain. Each branch buys its card in one of two currencies:

| currency | branches | how the card is chosen |
|---|---|---|
| **name** (identity) | SPELL `engine.py:267,272,277` · RUSH `:305` · ATTACK-FLOOR `:324` · COMBO `:342` · DEFEND `:368,386,396-400` · SUPPORT `:466` · FINISH `:502` · PUSH `:516` · SPAWNER `:437` | `_pick(hand, "Musketeer", e)` — a substring match on `h["name"]` (`engine.py:30-35`) |
| **cost + slot** (no identity) | CYCLE `:646-679` · the `cheapest` fallback inside DEFEND `:399-400` · the cycle threshold `:583` · low-conf path `:132-178` | `min(hand, key=cost)` / `min(..., (cost, slot))` |

The affordability gate that every branch passes through is cost-only: `playable = [h for h in hand if
h["ready"] and h["cost"] <= e]` (`engine.py:190`).

### 1.2 Measured decision mix (5 daily logs, 165 matches, 5,500 decisions)

| reason | n | % | currency |
|---|---:|---:|---|
| LOW-CONF CYCLE | 1,241 | 22.6 | cost+slot |
| SUPPORT | 1,151 | 20.9 | **name** |
| CYCLE | 1,097 | 19.9 | cost+slot |
| DEFEND | 932 | 16.9 | **name** |
| OPENING CYCLE | 259 | 4.7 | cost+slot |
| COMBO | 245 | 4.5 | **name** |
| DEFEND LOW-CONF | 221 | 4.0 | cost+slot |
| ATTACK-FLOOR | 182 | 3.3 | **name** |
| SPELL | 92 | 1.7 | **name** |
| PUSH | 78 | 1.4 | **name** (but cost 5 = unique) |
| DEFEND-AIR | 2 | 0.0 | **name** |

**Cost/slot-only: 2,818 = 51.2 %. Name-based: 2,682 = 48.8 %.**

### 1.3 What the name is actually used for

Read the 48.8 % again and ask what the branch would do with the *cost* instead of the name, in this deck:

| rule | what it wants | can cost do it? |
|---|---|---|
| PUSH `:516` | the win-condition card | **Yes, free** — Giant is the only cost-5 card, so `cost == 5` identifies it exactly (LABEL-PLAN §6: the one card that *is* identifiable) |
| DEFEND `:395-400` | a troop of cost ≤ `defence_max_cost` (4) | Yes, **except** it must not be the Fireball |
| SUPPORT / COMBO `:466,342` | a ranged troop, affordable | Yes, **except** the Fireball |
| ATTACK-FLOOR `:324` | Giant → Mini → Musketeer → … | Partly: cost 5 works; below that it is a preference order over troops, not an identity |
| SPELL / FINISH `:267,502` | **Fireball specifically** | **No** — Fireball, Mini P.E.K.K.A and Musketeer all cost 4 |
| DEFEND-AIR `:368` | **Minions specifically** | No at cost 3 (Minions vs Archers) — but this fired **2 times in 5,500 decisions** |
| CYCLE `:646` | cheapest **non-spell** | Needs "is it a spell", i.e. the same cost-4 question |

So the name is doing two jobs, and only one of them needs identity:

- **role**: spell / troop / win-condition — resolved by cost for 7 of 8 cards;
- **identity within a cost group**: *only* Fireball vs {Mini P.E.K.K.A, Musketeer} at cost 4, and Minions vs
  Archers at cost 3, change anything. Goblins vs Spear Goblins (both cost 2) are interchangeable for every rule in
  `_decide`.

### 1.4 The irreducible residue, quantified

- **1.7 %** of decisions (92 SPELL) require the true identity of a cost-4 slot.
- **+~1.3 plays/match** of collateral damage: the `never cycle a spell` guard (`engine.py:642-648`) depends on the
  name, and the measured cost of getting it wrong is 40 of 49 Fireball deploys going out as "LOW-CONF CYCLE"
  (`engine.py:137-139`) — a 4-elixir spell dumped at a lane.
- **0 decisions** require knowing whether a cost-2 slot is Goblins or Spear Goblins.
- **PUSH needs nothing**: cost 5 ⇒ Giant.

A reader that returns cost + 4 slots + a *confidence* and only names a card when it is sure would satisfy every
rule except 1.7 % of decisions. **"All four cards identified" is not the requirement; "no play on an unverified
label" is.**

---

## 2. What a misidentification costs today (measured)

### 2.1 There is no second opinion on the label

Cost is not read from the pixels — it is looked up from the *identity*: `name, cost, _h = self.tpl[j]`
(`senses.py:154`), then re-derived again from the deck table keyed by name (`runner.py:1163-1178`). Consequences:

- a wrong name **is** a wrong cost, so it corrupts `playable` (`engine.py:190`), `cheapest` (`:226`) and the cycle
  threshold (`:583`);
- a slot labelled "Musketeer" (4) that actually holds Goblins (2) is **withheld as unaffordable** at 2–3 elixir —
  a lost play; the reverse direction attempts an unaffordable tap (the 295 `unaffordable` rejects below);
- the label can only be contradicted by elixir, and only 29 % of plays are checked that way.

### 2.2 Deploy outcomes (165 match summaries)

| outcome | n | % of 4,212 attempts |
|---|---:|---:|
| confirmed | 3,659 | **86.9** |
| — confirmed by **elixir fall** (independent) | 1,063 | 29.1 % of confirmed |
| — confirmed by **"hand advanced"** (the reader's own next read — circular) | 2,596 | 70.9 % of confirmed |
| `unaffordable` (retry saw elixir < cost) | 295 | 7.0 |
| no-spend, retried at a new x | 231 | 5.5 |
| gave up ("still in hand after retry") | 22 | 0.5 |
| unreadable, no verdict | 5 | 0.1 |

**70.9 % of "confirmed" plays are confirmed by the very reader under test.** The elixir channel (the one
independent instrument) is only consulted when a drop is visible, and `_verify_pending` (`runner.py:436-517`)
compares it against `cost` — which came from the name, so a same-cost swap passes silently.

### 2.3 The direct signature of a wrong label: same card twice in a row

A correct reader with a confirmed spend can never name the same card on two consecutive decisions: after a play the
card goes to the back of the 8-card cycle and needs ≥4 more plays to return. Measured over 5,336 same-match
consecutive decision pairs (165 matches):

- **703 pairs (13.2 %) name the same card twice in a row**; that is 16.1 % of the 4,374 same-card replay pairs in
  those matches.
- Only **230** of those can be a genuinely failed tap (the logged no-spend retries); the rest are label/state noise.
- **543 of the 703 come from the name rules** — SUPPORT 298, DEFEND 131, COMBO 60, ATTACK-FLOOR 54 — and only 85
  from the low-confidence path. That is the engine's own comment at `engine.py:722-725` ("SUPPORT Archers eight
  times in 30 s") showing up as a statistic.
- **Conservative floor: ≥473 (8.9 % of all consecutive decision pairs)** are same-card back-to-back plays that a
  correct reader could not produce.

Widening the window: **1,465 of 4,374 replay pairs (33.5 %) replay a card within 3 plays**, i.e. inside the
impossible part of the cycle. That number is an upper bound (it includes failed taps and `cycle_memory=0`, see
below), but it is the right order of magnitude for how often the hand model is wrong at the point of acting.

### 2.4 The guard that would have caught this is switched off

`cycle_memory` — "a card cannot return for this many plays" — is implemented (`engine.py:742-758`) and set to
**0** in the shipped chain (`strategy.py:1476`, v9.1 → … → v9.12 inherits it). It was switched off after a 4W–38L
block that the code's own notes now call **confounded** by a stale-clock bug, and re-running it gave 4W–6L —
i.e. the guard was never actually A/B'd (`strategy.py:1446-1480`). Only `same_card_gap = 2.0 s`
(`engine.py:765-770`) remains, which is a timing gate, not a cycle gate.

**Bottom line for §2:** a wrong label does not usually crash anything — it produces a *plausible wrong play* about
10–16 % of the time, 71 % of confirmations cannot see it, and the one cheap structural guard against it is off.

---

## 3. Interventions that need no better reader, ranked

Ranked by expected win-rate gain per unit of implementation + risk. All are flag-gated arms; none touches the
model.

### I1 — Make cost independent of identity (highest value, medium cost) ★ recommended first

Read the per-slot **cost badge** and use it as the primary key; accept a name only if its deck cost agrees with the
badge.

- The badge is the project's one *validated* instrument: `data/badge_costs.npz` reproduces the deck cost mix
  2:2:3:1 within 0.07 and its cost-5 cluster was 92/92 Giant (LABEL-PLAN §2). It exists, is used offline by four
  tools, and is **not wired into `senses.read`**.
- On disagreement, emit `name_unknown, cost=c` and let the engine treat the slot as a generic cost-c troop. Cost 5
  still means Giant (so PUSH survives), and every cost-2/3/4 role decision keeps working.
- Removes the wrong-cost propagation of §2.1: a bad label can no longer hide a playable card or select an
  unaffordable one.
- **Cost:** ~60–100 lines (`senses.py` hand loop + `runner.py:1163-1178`), one flag. **Risk:** badge reads are
  noisy per frame (58–71 % valid-cost on singles) — mitigate with the per-epoch/temporal-majority trick already
  specified in LABEL-PLAN §4 Step 2.

### I2 — Gate *every* name rule on that slot's own margin (highest value, lowest cost) ★ do with I1

`sure = [h for h in playable if not _is_amb(h, s)]` already exists (`engine.py:209-212`) but the low-confidence
gate above it uses the **mean** of the playable margins (`engine.py:201-205`). One confident slot therefore drags
three coin flips past the gate, and SUPPORT/DEFEND then name the coin flips — the 543-repeat class of §2.3.

- Change: a name rule may only select a slot whose own `margin >= amb_margin`; otherwise that slot is demoted to
  the cost-based path for this frame.
- **Cost:** ~10 lines, flag only. **Risk:** fewer name-rule plays (more LOW-CONF CYCLE). Guard-rail: deploys/min and
  the win/loss band, not low-conf %.

### I3 — Recover the 13 % of plays that never happen (largest measured gradient, low cost)

553 of 4,212 attempts (13.1 %) do not confirm. 295 are `unaffordable` — a click the engine should never have made
given `cost <= e` (`engine.py:190`) at decision time, which means the cost used at the gate was stale or wrong, or
the bar moved during the 1.15 s slot wait (`runner.py:1033`). 231 are no-spend retries — taps at a slot whose
readiness was stale.

- Fix: re-check affordability from the *badge cost* (I1) and `elixir_conf` immediately before the tap, and skip the
  attempt instead of burning a 2–3 s retry cycle.
- Why it ranks high: this is the only variable with a measured, monotone win-rate gradient (6 % → 31 % → 46 % →
  56 % across the deploy bands, §0). Recovering ~2 plays/match in the 15–24 band is worth more than any label fix.
- **Cost:** ~20 lines in `deploy()`/`_verify_pending`. **Risk:** low; it only removes gestures that already fail.

### I4 — Read the deploy log back and repair the hand (the one the task names; do *not* do it yet)

`_log_deploy` (`runner.py:203-221`) already writes `{t, slot, card, cost, elixir_drop, confirmed_by}` and **nothing
reads it**. The principled version is LABEL-PLAN §3's queue (`slide(H,Q,k)`), which would make the hand a
deterministic state machine.

- In the live loop it collapses to: after an **elixir-confirmed** play at slot k, suppress that name for the next 4
  plays. That is exactly `cycle_memory` (§2.4) — already built, already switched off, never cleanly A/B'd.
- It would have caught the 543-repeat class, but on ~29 % of plays (the elixir-confirmed share) only.
- **Cost:** ~40 lines + an A/B. **Risk:** the 4W–38L scare is confounded but real enough to require a pre-registered
  arm. **Recommendation:** queue it behind I1–I3, and only as a 30-match arm with `cycle_memory=4` vs 0 on the same
  build that fixed the clock.

> Note on "wait for the hand to be re-read after a play": **already true** — every decision takes a fresh frame
> (`runner.py:1124-1127`), ~0.7 s after the previous one. The hand *is* re-read; it is simply re-read by the same
> fallible reader, so waiting adds nothing. The value is in *verifying* the new read (I1), not in the wait.

---

## 4. Is "100 % reader" the right goal?

**No, on four independent grounds:**

1. **It is not attainable.** Two same-cost cards are indistinguishable in every recorded signal — proof in
   LABEL-PLAN §6; the four reader variants land at 65–99 % "impossible hand" rates and the colour matcher is
   unstable at ~66 % cost. Only a human/VLM seed breaks it, and that is a *labelling* budget, not a reader.
2. **It is not what raises win rate.** The decoder rebuild moved low-confidence from 94 % to 17–29 % and the win
   rate did not move (`docs/STATUS.md`). Across 938 matches, deploy count explains wins; label quality has never
   shown a dose-response.
3. **It is not what the decisions need.** 51.2 % of decisions are cost/slot-only today; of the rest, all but 1.7 %
   need a cost class, and cost class is available from a validated badge that does not depend on identity.
4. **It sets an unmeasurable target.** "100 % identity" needs the labelled tiles that blocked the team; "wrong-card
   plays per match" is measurable today from the deploy log + the same-card-twice test of §2.3, with zero labels.

**Replace it with two measurable goals:**

- **Primary:** a name rule may tap a slot whose label is unverified on ≤2 % of decisions (today 543 of 5,336
  consecutive decision pairs are name-rule same-card repeats, ≈10 %).
- **Secondary:** ≤5 % of deploy attempts unconfirmed (currently 13.1 %).

**Would change this answer:** a pre-registered 30-match block where a *perfect* reader is simulated offline (replay
the logged hands with ground-truth names and count how many decisions change card). If that number exceeds ~10 % of
decisions, identity is worth chasing. The decision-mix table in §1.2 predicts it will be <3 %.

---

## 5. One-line summary

The bot does not need to know *which* card it holds; it needs to stop playing when it does not know **what that
slot costs**. Wire the badge in as an independent cost channel, refuse to let a name rule touch a low-margin slot,
and spend the recovered effort on executing the 13 % of plays that currently never happen — that is where the
measured win rate lives.

---

## 6. Reproduce

```bash
cd /Users/jerryho/.hermes/cache/scratch/cra
# decision mix / low-conf share (regex over the 5 daily logs)
python3 - <<'PY'
import re,glob,os,collections
dec=re.compile(r"^t=\s*[\d.]+s (.*?) -> (.+?) \((\d+)\) @")
def key(r):
    if r.startswith("LOW-CONF CYCLE"): return "LOW-CONF CYCLE"
    if r.startswith("DEFEND LOW-CONF"): return "DEFEND LOW-CONF"
    if r.startswith("OPENING"): return "OPENING CYCLE"
    return r.split()[0]
c=collections.Counter()
for f in sorted(glob.glob(os.path.expanduser("~/.hermes/cra/daily/*.out"))):
    for l in open(f,errors="replace"):
        m=dec.match(l.strip())
        if m: c[key(m.group(1))]+=1
print(c, sum(c.values()))   # 5500
PY
# deploy outcomes: grep "deploys: confirmed" over the same logs; win-rate bands from
# /tmp/cra-daily/runs/results.jsonl (fields: verdict, deploys, defends, strategy)
grep -h "deploys: confirmed" ~/.hermes/cra/daily/*.out | head
```

Code references: `autoplay/engine.py` (decision chain, 181-825), `autoplay/runner.py` (deploy 994-1071,
`_verify_pending` 436-517, cost-from-name 1163-1178, `_log_deploy` 203-221), `autoplay/senses.py` (hand read
118-165), `autoplay/strategy.py` (v9.1 notes 1446-1480, V912 1634-1648).
