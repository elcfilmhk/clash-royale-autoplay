# Hand-tile labelling — audit and plan (2026-12-13)

Status: design only. This document does not change bot code. It audits the two failed labellers, states what the
recording can and cannot prove, and specifies one correct algorithm with its failure modes and gates.

Dataset under audit: `~/.hermes/cra/daily/2026-12-13.out` (5 matches, 96 decisions, 43 spends) joined to
`/tmp/cra-daily/runs/frames/` (5 clips, 492 frames). Deck (`current-ladder`):
`Goblins 2 · Archers 3 · Minions 3 · Spear Goblins 2 · Fireball 4 · Giant 5 · Mini P.E.K.K.A 4 · Musketeer 4`
— cost multiset **2:2:3:3:4:4:4:5**.

---

## 0. Verdict (read this first)

**Recommend option (c): a per-match, whole-match hand *queue* reconstruction.** Treat the four hand tiles, the
"next" preview and the three hidden cards as one ordered 8-card draw cycle and replay it as a deterministic state
machine driven by the confirmed-spend timestamps. This is the only candidate that does not guess "which tile
changed"; it derives the entire ordered hand, slot by slot, for every frame, from the hand mechanic itself.

**But (c) alone cannot produce *identity* labels, and the audit proves why.** The only ground-truth channels in the
recording are (1) *when* a spend happened and (2) the *cost* badge per slot. Cost resolves a card only to its cost
group. Two cards of equal cost are indistinguishable in **every** recorded signal (badge, elixir trace, timings,
art matcher — see §4 and §6). The deck has cost groups {Goblins,Spear Goblins}=2, {Archers,Minions}=3,
{Fireball,Mini P.E.K.K.A,Musketeer}=4, {Giant}=5. So **7 of the 8 cards are provably unidentifiable from what is
recorded; only Giant (unique cost 5) is.** The log's card *names* are the broken reader's own guesses, so using
them as labels is circular and, measured here, sometimes wrong (§6).

**Consequence:** the correct pipeline is *(c) queue reconstruction for propagation + cost*, **seeded by a tiny
human (or VLM) identity anchor** — one labelled frame per match, 4 tiles, ~20 tiles total for the whole dataset.
The queue then stretches those 20 human tiles into per-slot identity labels for all ~492 frames, because a card's
identity never changes as it cycles. Pure automated identity labelling is **impossible**; cost-and-Giant labelling
and slot tracking are **fully automatic**.

---

## 1. Why the two existing heuristics fail (root cause)

Both `build_hand_dataset.py` heuristics assume **one** tile changes per play. It does not:

> Playing the card in slot *k* (0-indexed, left→right) removes that card to the back of the 8-card cycle, the cards
> in slots *k+1…3* slide left, and **one** new card enters at slot 3 (the right end, fed by the "next" preview).

So a play changes slots *k…3* — **4 − k tiles**, not one. Only the rightmost slot (k=3) changes exactly one tile.
Slot-differencing ("argmax single-tile change") therefore lands on whichever of the 2–4 changed tiles has the
largest pixel delta — biased toward the *arriving* card or a high-contrast neighbour — which is exactly the
"69.7 % Goblins" and "66.1 % Minions" collapses. The set-difference variant correctly notes that the played card is
the only card present-before / absent-after, but the art-only crop cannot score "same card" reliably enough to make
that difference meaningful (architecture §4: art matching clears its gate on 0.0–13.8 % of frames). **Neither
heuristic contains the information needed; the fix is not a better difference, it is to stop differencing tiles.**

---

## 2. What the recording actually contains (measured)

| signal | source | reliability (measured this session) |
|---|---|---|
| frame + match-relative `t` | `manifest.jsonl` | solid; ~1.0–1.7 fps, 492 frames / 5 clips |
| decision: reason, **card name**, cost, target, `elixir_before` | log | name = **reader output**, circular as a label |
| *that* a spend happened | elixir drop between consecutive decisions > 0.5 | reliable (regen ≈0.36/s ⇒ any drop > 0.5 is a spend) |
| the spend's **cost** | — | **not recoverable** from decision elixir diffs: regen over a variable interval. Measured: "Giant(5)" shows a 3.88 drop, "Musketeer(4)" a 1.41 drop |
| **cost per slot** (badge) | `data/badge_costs.npz` kNN on thresholded digit bitmaps | the one validated instrument: clusters reproduce 2:2:3:1 within 0.07; cost-5 cluster 92/92 = Giant. **Per-frame noisy** (§5) |
| played **slot** | log | printed only on the low-conf path (`LOW-CONF … slot N`, 26/96) and on `[deploy] … no spend` lines. Absent from the normal `-> Card (c) @(x,y)` decision line |

Two structural defects of the recording, both fatal to any `t`-window differencing (including the current labeller):

- **Frame↔match join is not verified.** The 5 clips are joined to the 5 matches only by ordering. Testing
  frame-elixir at each decision's `t` against the logged `elixir_before`, sequential `clip_k↔match_k` is the global
  min-error assignment (mean abs err 0.52–0.87 on the plausible pairs) but the elixir read itself errs ~0.6–0.9, and
  non-sequential ties exist (both clip 1 and clip 3 fit match 4 about as well as their sequential match). A
  `before/after` window built on an unverified join can straddle two different matches.
- **Elixir diff ≠ card cost** (regen), so the current `--before 2 --after 3` windows and the "cost must match" check
  are operating on a noisy, systematically-underestimated quantity.

---

## 3. The queue model (the deterministic core)

Per match, the draw order is a circular queue of the 8 deck cards. State = ordered hand `H` (4 names, left→right)
plus a FIFO `Q` of the other 4 (front = the "next"/preview card, then 3 hidden).

```
slide(H, Q, k):                       # k = slot actually played, 0..3
    played = H[k]
    H' = H[:k] + H[k+1:] + [Q[0]]     # right side slides left; next card enters at slot 3
    Q' = Q[1:] + [played]             # played card goes to the back of the cycle
    return H', Q'
```

Invariants that make this exact and self-checking:
- **Set evolution is slot-independent.** `set(H') = set(H) − {played} + {Q[0]}` regardless of `k`. (This is why
  set-difference is *conceptually* right but identity-poor.)
- **The hand is constant between spends.** No spend ⇒ no state change. So frames between two spend timestamps all
  show the same ordered hand — this is the lever that turns 43 sparse events into 492 labelled frames.
- **Every card's identity is fixed for the whole match.** Once a card is identified once, it is identified in every
  slot it later occupies until it is played and re-drawn.

---

## 4. Recommended algorithm — "queue census + minimal seed"

Runs per match; a match that fails any check is dropped, never patched.

### Step 1 — join and segment into hand-epochs
- Assume `clip_k ↔ match_k`; **verify** (mean abs err of frame-elixir vs logged `elixir_before` at decision times
  < 1.0 elixir). Drop the clip if it fails.
- Spend boundaries: sort decisions by `t`; a spend occurs between decision *i* and *i+1* when
  `elixir_before[i] − elixir_before[i+1] > 0.5`. Boundary time = `t_i`. (When the verbose `[deploy] … played
  (elixir fell X of Y)` line is present, prefer it: it gives slot + exact delta.) **Do not** use a decision line as a
  boundary by itself — failed/greyed taps print decisions but spend nothing.
- This yields epochs `E_0 … E_p` (`p = #spends`). Measured: 11/8/18/8/3 epochs across the 5 matches.

### Step 2 — robust cost vector per epoch (temporal majority)
- For each epoch, for each slot `s`, gather the badge cost over the epoch's *settled* frames (exclude frames within
  ±0.7 s of either boundary — mid-animation empty/ sliding slots corrupt the read).
- Per slot take the **mode** over reads that are in the deck cost multiset; confidence = mode fraction.
  If < 0.6, mark the slot `?`. → `C_j ∈ {2,3,4,5,?}^4`.
- Rationale: per-frame badge is too noisy to trust singly (see §5); a per-epoch mode over 5–15 frames is stable.

### Step 3 — enumerate initial states compatible with `C_0`
- Candidate ordered hands `H_0`: all ordered 4-tuples of distinct deck cards whose cost matches `C_0` on every
  non-`?` slot.
- Candidate `Q_0`: all 24 orderings of the remaining 4 cards.
- Initial hypothesis set = (hands) × 24. Anchoring on a *settled* early epoch (usually `C_1`, since `E_0` often
  straddles match start where the hand is not yet rendered) keeps this small.

### Step 4 — replay spends with per-epoch pruning (search, not guess)
For each hypothesis, walk the spend boundaries in order. At boundary `j`, **branch over the 4 possible played slots
`k`**, apply `slide`, and keep only branches whose resulting `H_j` is **mask-compatible** with `C_j` (for every slot
`s` with `C_j[s] ≠ ?`: `cost(H_j[s]) == C_j[s]`). This is the crucial difference from differencing: we never look at
*pixels changing*; we test the whole ordered hand against the per-slot cost mask and let the wrong slots die.

- If one slot survives → determined.
- If 2–3 slots survive → they are necessarily same-cost (a genuine ambiguity); **branch and keep both**.
- If zero survive → the hypothesis is wrong (or a spend was missed); drop the hypothesis.
- If no hypothesis survives the whole match → the match is unusable (missed spend / bad join); drop it.

Result: a set `Traj` of surviving full-match trajectories (ordered hand per epoch).

### Step 5 — consensus labelling (what the queue proves on its own)
For every frame in epoch `j`, slot `s`:
- all trajectories agree on a card **and** it matches `C_j[s]` → **emit identity label**, conf `high`.
- trajectories agree on *cost* but not identity → **emit cost-only** (or route to seed, below). This is where the
  7 same-cost cards land before seeding.
- `C_j[s] == ?` or disagreement on cost → **drop** the tile.

### Step 6 — minimal identity seed (the only human input)
Human- (or VLM-) label **one settled frame per match** (4 tiles) — the `E_0`/`E_1` anchor. Intersect `Traj` with the
seed; because the seed picks the actual card in each of 4 slots, it collapses the same-cost branches. Then Step 5
emits identity labels for the *entire* match. ~20 human tiles total unlock ~1,900 tile labels.
(If seeding one frame still leaves a same-cost pair ambiguous somewhere, the seed must include one instance of each
card that appears ambiguous in that match — still ≤8 human tiles per match.)

### Step 7 — output
`data/hand_labels/index.csv`: `path, match, epoch, slot, card, cost, conf, kind` (`kind ∈ {identity, cost_only}`).
Retain `cost_only` rows for a future cost-aware model; they are not identity training data.

---

## 5. Failure modes and mitigations

1. **Same-cost indistinguishability (fundamental, proven §6).** Unseeded, only Giant is identifiable. → Step 6 seed
   is mandatory, not optional.
2. **Badge per-frame noise.** Measured on the 5 clips: the badge yields a valid 4-subset of deck costs on only
   **58–71 %** of frames, and consecutive frames have identical cost vectors on only **22–32 %** — i.e. per-frame
   reads flicker even while the hand is static. → per-epoch temporal majority is required; never trust a single frame.
3. **Short epochs.** Play bursts < 2 s apart leave < 2 settled frames → `?` slots → those epochs lose labels. Accept
   the coverage loss; do not lower the settling window (it re-admits animation frames).
4. **Elixir-diff is not a cost.** Never derive the played card's cost from decision `elixir_before` gaps. Cost comes
   from the badge mask only; elixir only marks *that* a spend occurred.
5. **Circular log names.** The decision log's card name is the reader's output — the very thing being replaced. Using
   it as a training label teaches the model its own bias. Names may enter only as *hypotheses* that Step 4 must
   independently confirm via the cost mask; a name never overrides a cost-mask rejection.
6. **Unverified / wrong clip↔match join.** Enforce the Step-1 elixir check per clip; drop mismatches. (Permanent fix
   is instrumentation — §7.)
7. **Missed spend ⇒ desync.** A spend the log fails to bracket silently shifts the hand. Detect via "no surviving
   hypothesis" and re-anchor from the next settled epoch with a re-seed, or drop the remainder of the match.
8. **Wrong initial hand (battle-start not rendered).** If `C_0` is mostly `?`, anchor on `C_1`; if still ambiguous,
   drop the match rather than guess.
9. **Duplicate / greyed taps.** A tapped-but-unaffordable card spends nothing and changes no tile; the `>0.5` elixir
   test already excludes it, so it creates no epoch. Confirmed by the 3 `no spend` retry lines in this log.

---

## 6. Proof: automated identity labelling is impossible from what is recorded

**Claim.** For every card except Giant, no function of the recorded signals (frames, badge cost per slot, decision
elixir trace, event timings) can determine its identity.

*Proof.* Consider two matches identical in every recorded channel except that two same-cost cards (say Goblins and
Spear Goblins, both cost 2) are swapped in the initial draw order. Their per-slot cost-badge sequences are identical
(both read "2" in the slots they occupy, at all times, because the badge reports cost not art and both cost 2). Their
elixir traces are identical (both cost 2 when played). Their event timings are identical (the strategy plays the same
slots). The art matcher cannot separate them (§4 of the architecture: hand-built descriptors clear the margin gate on
0.0–13.8 % of frames and collapse onto a few bright arts; k-means mixes costs). Therefore every recorded signal is
identical under the swap, so no deterministic or probabilistic function of the recording can name which is which.
The same argument removes the distinction Archers/Minions (cost 3) and among Fireball/Mini P.E.K.K.A/Musketeer
(cost 4). Giant is the sole cost-5 card and is therefore identifiable to cost = identity. ∎

The **only** escapes are an identity-bearing observation the current pipeline lacks: a human label, a VLM read of a
sharp tile, or a *new* signal in the bot (e.g. the art-matched name recorded at deploy time alongside its confirmed
slot and spend — which would still need an independent accuracy check, but would at least be per-play and slot-pinned).
This is exactly why (c) must be seeded.

**Why not (a), (b), (d) alone.** (a) set transitions: gives the hand *set*, not per-slot identity, and the set is
cost-ambiguous identically to §6 — no gain over (b). (b) cost badge: resolves cost, and by §6 cannot exceed
"1 of 8 identified". (d) VLM-seed + self-train: self-training on the reader's own output compounds exactly the
same-cost bias §6 describes; it is only safe *after* the deterministic queue fixes which slot each seed lands in —
i.e. (d) is useful only as the Step-6 seed of (c), never standalone.

---

## 7. Instrumentation the bot should add (recommended; not done here)

The audit's single biggest lever is not a smarter labeller — it is 2 fields on the deploy path:

- **Print the deployed slot and the post-tap elixir delta on the SUCCESS path.** The runner already knows `slot`
  (`_do_deploy`) and already measures `elixir_before − st['elixir']` right after the tap (`_probe_deploy`, ~0.3 s
  later, which — unlike the decision-to-decision gap — *is* the card's cost within a fraction of a point). Today that
  line prints only on failure/verbose. Emitting `[deploy] Card slot k played (fell X)` for every confirmed play turns
  Step 1's timestamps into exact `(t, slot, cost)` events and removes the join, the elixir-cost ambiguity, and most
  of the missed-spend risk at once.
- **Record the match id in `manifest.jsonl`** so clips join to matches by identity, not ordering.

With those two fields, the queue model's only remaining unknown is identity, and the seed shrinks to "label each card
once per session" rather than per match.

---

## 8. Verification — three gates, only one of which is real

Run after every build; publish all three, never just the flattering one.

**Gate A — cost mix (independent, MUST pass).** The emitted *cost* distribution (over `identity` + `cost_only` rows)
must reproduce the deck's **2:2:3:3:4:4:4:5** proportions, weighted by frames-per-epoch. This uses only the badge, the
one validated instrument, so it is not circular. A queue that produces the wrong cost mix is wrong regardless of
identity. Tolerance: max per-cost deviation ≤ 0.10 of deck share (accounting for frame weighting).

**Gate B — play mix (requested; necessary-not-sufficient).** The emitted *identity* distribution vs the log's named
distribution (Minions 19, Goblins 17, Spear Goblins 16, Mini P.E.K.K.A 15, Archers 14, Musketeer 11, Giant 3,
Fireball 1 over 96 decisions). Accept only if max deviation ≤ 0.20 — the existing `build_hand_dataset.py` gate.
Two honest caveats, printed with the result:
1. **It is circular.** The reference is the reader's own names. A labeller that inherits the reader's bias can pass
   this gate while being wrong in the same direction. It catches gross collapses (the 69.7 % / 66.1 % failures) but
   cannot certify correctness.
2. **It is a unit mismatch.** The reference counts *intents over decisions*; the labels are *tiles over frames*
   (weighted by frames-per-epoch) and exclude failed/no-spend taps. Even a perfect labeller will not match it
   exactly, so use it as a sanity band, not an equality test.

**Gate C — held-out human labels (the only real correctness gate).** Human-label ≥30 tiles across the dataset,
disjoint from the Step-6 seed. Report per-slot **identity accuracy** and **cost accuracy**. Target: identity ≥ 90 %,
cost ≥ 95 %. This is the gate that certifies the labeller; A and B are cheap tripwires.

Expected coverage on this dataset: 43 spends → 44 epochs → 492 frames; if the join and epoch-cost checks pass and one
seed frame per match is supplied, expect identity labels on the large majority of settled frames (~1,000–1,800 tiles),
with the rest `cost_only` or dropped at short epochs / `?` slots.

---

## 9. One-paragraph summary

Stop differencing tiles — a play changes up to four of them. Model the hand as an ordered 8-card draw cycle
(`slide(H,Q,k)`), segment each match into hand-epochs at confirmed spends, read a robust **cost** vector per epoch by
temporal majority of the badge, and replay the queue by branching over played slots and pruning each epoch against its
cost mask. This yields exact slot tracking and cost labels automatically, but — provably — cannot name the 7 cards that
share a cost. Break that ambiguity with a ~20-tile human seed (one settled frame per match), then propagate identity
through the queue. Verify with an independent cost-mix gate, the requested (but circular, necessary-not-sufficient)
play-mix gate, and a ≥30-tile held-out accuracy gate. Fix the pipeline for good by logging the deployed slot and the
post-tap elixir delta on every confirmed play.
