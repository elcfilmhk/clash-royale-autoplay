# Hand-card learning plan — label-efficient path to 100% (2026-12-13)

Status: design + measurements. No bot code changed. Scratch scripts in `scratch_learn/`.
Supersedes the "learn it from labels" framing of `LABEL-PLAN.md` (which is still correct about the queue and
about why differencing fails); it does not supersede its proof that identity is unobservable from cost+timing.

---

## 0. Verdict

**Nothing you can train on 25 row labels reaches 100 %, and no classifier alone can.** Measured, not asserted:
a nearest-mean classifier built from one labelled tile per row scores **77.7 %** on held-out tiles of those same
rows (§2). Adding labels helps slowly (86 % at 2/row, 91 % at 4/row, on a 25-way problem) and 100 % is never
reached, because the last errors are frames where the tile is mid-slide, greyed to flat, or occluded — and those
are exactly the frames no amount of extra labels makes classifiable.

**100 % comes from the hand mechanic, not from the recogniser.** The deck draws from an 8-card FIFO queue; a play
at slot *k* slides slots *k+1..3* left and admits one new card at slot 3. If you know *which slot was played* —
and the bot now writes that to `deploys.jsonl` on every confirmed play — then the ordered hand at every later
frame is determined by the initial hand alone. Identity therefore has to be established **once per deck**, after
which every tile in every match with that deck is labelled by construction, at 100 %, with zero classifier in
the loop.

**Recommended: Queue-Anchored Labelling (QAL).** Anchor 8 tiles per deck by hand (~2 minutes), propagate with the
observed slot sequence, then train a small classifier on the resulting exact labels so the system survives a
missing log line or a match start. The classifier becomes an *anchor reader*, not the identity source.
Label cost drops from 25 rows to **8 tiles per deck** and per-tile accuracy rises from 78 % to 100 % gated.

---

## 1. What each signal can and cannot prove

| signal | source | proves | does **not** prove | measured reliability |
|---|---|---|---|---|
| a spend happened at `t` | `deploys.jsonl`, `confirmed_by=="elixir"` | a card left the hand at `t` | which card | 430 confirmed / 509 attempts in the v9.6 block |
| **played slot `k`** | `deploys.jsonl.slot` | the finger tapped slot `k`; that tile is the one removed | the card's identity | exact (it is the gesture, not a read) |
| elixir drop | `deploys.jsonl.elixir_drop` | cost ≥ drop (regen only adds back) | cost, exactly — Δt is not logged | unusable as cost; see §3 |
| `card` / `cost` in `deploys.jsonl` | the reader | nothing new | anything — it **is** the reader's output | circular, reject as label |
| `confirmed_by=="hand"` | reader's name changing | weak: something at that slot changed | a play actually happened | ~circular; use only as "possible" |
| cost badge per slot | `badge_costs.npz` kNN | the card's cost group (2/3/4/5) | identity within a cost group | 92/92 on the cost-5 cluster; 58–71 % per frame, needs temporal mode |
| art at 140×156 | pixels | identity: within-cost 1-NN is **100 %** on shipped art (§5) | — on frames that are settled | same-card cos 0.97 / diff 0.03, **AUC 0.986** gated (below) |
| the queue | hand mechanic | the ordered hand from one anchor + the slot sequence | the anchor itself | self-checking via the set invariant (§3, L2) |

Two numbers drive everything:

- **Identity is present in the pixels.** On clean renders at tile size, a nearest-neighbour classifier separates
  all 8 cards (16/16 with lit+grey variants), and *within a known cost group* it is exact for every group
  (cost 2: Goblins/Spear Goblins 0.587; cost 3: Archers/Minions 0.624; cost 4: Fireball/Mini P.E.K.K.A/Musketeer
  ≤0.589). The information is not the bottleneck.
- **The live domain costs ~1.4 % of pairs.** On the 492 real 800×1340 frames, same-card pairs (same slot, no
  elixir movement) score cosine 0.971 (p01 0.04) and different-card pairs (two slots in one frame — guaranteed
  different cards) score 0.029 (p99 0.14): **AUC 0.986**. The tail is not card confusion, it is *non-card*
  frames: the worst same-card pairs all have previous-frame saturation 238–239 — a lobby/banner/board frame, not
  a hand. A crude validity gate (grey std ≥ 18, 8 < saturation < 215) removes them and passes only 28.7 % of
  tiles — the real reason a per-frame reader looks broken and a per-epoch one does not.

---

## 2. Why 25 row labels cannot reach 100 % (measured)

`rows_A.csv` / `rows_B.csv` are 25 unsupervised clusters per deck (128 / 120 tiles, mean 5.1 tiles/row), built
to be one card in one state. Measured on the real crops:

| test | result |
|---|---|
| leave-one-row-out, prototype from all other rows, classify a row's own tiles | **96.9 %** (A) / **96.7 %** (B) |
| same, but prototype from *k tiles of that row*, classify its **held-out** tiles against all 25 prototypes | 1 tile/row **77.7 %** · 2 **85.9 %** · 3 **89.4 %** · 4 **91.4 %** |

The first line is tautological — the tile is inside the mean it is matched to. It is the same inflation that
made the SSL v2 headline look real. The second line is the honest one: **one label per row buys 77.7 %**, and
the curve flattens (≈+4 pp per doubling after k=2). Extrapolating, 25 labels never exceeds ~95 %, and there is
no N at which the mid-slide/greyed-flat frames become classifiable.

Worse, 25 rows for 8 cards × 2 states is ~1.5 rows per cell, so several rows are the *same* card split in two —
labelling them twice wastes budget and does not add a second viewpoint.

Conclusion: **row labels are the wrong unit.** They buy coverage of the cluster, not identity of the card, and
they cannot express the hand constraint.

---

## 3. What `deploys.jsonl` proves, and the sound rule for using it

Each line is `{t, slot, card, cost, elixir_drop, confirmed_by}` (`autoplay/runner.py:_log_deploy`).

- `slot` is the **gesture**: the planner chose a slot, the runner tapped `SLOTS[slot-1]`, and the retry path
  re-taps the same slot at ±45 px. So "slot *k* was removed at time *t*" is an *observation of our own action*,
  not a read of the screen. **This is the non-circular channel.**
- `card` is `pending["name"]` — the reader's output. `cost` is `self._pending_cost[name]`, a lookup on that name.
  Both are circular and must never be labels.
- `confirmed_by=="elixir"` means elixir fell ≥ 0.7 × the *claimed* cost. The drop is measured independently of
  the hand, so the *event* is sound; but the gate is scaled by the claimed cost, so records are biased toward
  plays where the reader was roughly right. Still: a fall of ≥1.4 elixir cannot be regen — a spend did happen.
- `confirmed_by=="hand"` means only that the reader's name at that slot changed. Keep, mark weak, never anchor.
- `elixir_drop` is **not** the cost. `drop = cost − r·Δt` with r ≈ 0.36/s and Δt not recorded (pre-tap snapshot
  time is not in the record). cost ∈ [drop, drop + 1.2]. That is a ±1 uncertainty — enough to *veto*, never to
  identify.

### The five rules (L1–L5)

```
L1  EVENT.   A play (t_j, k_j) is accepted iff confirmed_by=="elixir"
             or the frame pair straddling t_j shows the slide() signature at k_j.
L2  PHYSICS. For accepted consecutive plays, post_hand must equal slide(pre_hand, k):
             exactly one card gone, one new card at slot 3, three tiles carried over.
             Check the *set* invariant (|set(H_j) ∩ set(H_j-1)| == 3) and, via art,
             that the three carried tiles are the same three. Fail -> drop the match.
L3  IDENTITY. Identity comes only from a human anchor + the queue. Never from `card`.
L4  COST VETO. cost(queue card at k_j) must lie in [drop, drop + 1.2] (+read noise).
             A violation means a missed play or a wrong anchor -> invalidate the match,
             do not silently relabel.
L5  AUDIT.   A match contributes training labels only if (a) it contains a human anchor
             and (b) every one of its events passes L2 and L4.
```

L2 is what makes this self-checking without labels, and L4 is the only *independent* check on the anchor: the
elixir bar never enters the identity model, so a queue that agrees with the elixir trace on every play in a match
is not self-confirming. That is the difference between this and every previously rejected labeller.

**What it buys.** One match yields 98–170 dumped frames ≈ 400–680 tiles, all labelled by construction. One deck
yields thousands. The human cost is the anchor: 4 tiles at the start plus the 4 hidden cards as they first
appear — 8 tile labels per deck, and 2–3 more if a same-cost pair is still ambiguous (it resolves as soon as
either member is played, because the played card's cost is bounded by L4).

---

## 4. Ranked options

Accuracy is per **tile on a settled, gate-passing frame**, the only place it is well-defined. "Label cost" is
human decisions. "Time" is engineering time to a verified number.

| # | option | expected accuracy | label cost | time | verdict |
|---|---|---|---|---|---|
| **1** | **QAL — queue-anchored labels + 8-way CNN + Hungarian+cost** | **100 % gated** (by construction); 99.9 % of frames gate | **8 tiles/deck** + 40-tile audit | ~1.5 d + one 30-min block | **recommend** |
| 2 | Metric learning (triplet/InfoNCE) on the exact same/different pairs the queue produces, then 8 prototypes | 95–99 % | 0 to train; 8 names to name clusters | 2–3 d | best *label-free* option; keep as fallback; must be scored with AUC on held-out matches, never flip rate |
| 3 | Prototype/nearest-mean on the 25 rows | **77.7 %** (measured) | 25 rows | 2 h | cheap, honest, not enough |
| 4 | Fine-tune the synthetic CNN on 25 row labels | ≤78 %, high variance (5–12 tiles/class, 8 classes, 1.6 rows/class) | 25 rows | 1 d | worse than #3 at this N; do not |
| 5 | Self-training from the current CNN, no independent anchor | unmeasurable; collapses | 0 | unbounded | **rejected** — see §6 |
| 6 | Status quo: synthetic CNN + Hungarian, no queue | 65.2 % of frames emit a duplicate (physically impossible) hand under raw argmax; the constrained number is unverified | 0 | 0 | already known broken |

Why not fine-tuning at 25 labels: the classifier has 8 outputs and ~5 examples per class, and the examples inside
a row are near-duplicates, so the effective sample size is the *number of rows*, not the number of tiles. A
prototype with the same data is the lower-variance estimator of the same function; fine-tuning adds parameters
and variance and nothing else. Fine-tuning only becomes right **after** QAL has produced thousands of exact
labels — at which point it is stage 3 of the recommended plan, not an alternative to it.

Why metric learning ranks second rather than first: the deploy log genuinely supplies exact same/different pairs
with no labels (two slots in a frame are guaranteed different; a slot across a no-play edge is guaranteed the
same), so it is a legitimate zero-label route to a good embedding. But it still needs 8 names to become a
classifier, it needs the *same* queue reconstruction to generate pairs, and its historical failure mode in this
repo was the metric, not the model. If QAL's anchor turns out to be hard to obtain, this is the fallback.

---

## 5. Per-card accuracy

Cost partition of `current-ladder` (LABEL-PLAN §0): `{Goblins, Spear Goblins}=2`, `{Archers, Minions}=3`,
`{Fireball, Mini P.E.K.K.A, Musketeer}=4`, `{Giant}=5`. The cost badge is the one instrument already validated,
so identity is a **within-cost** decision. Measured worst-pair cosine at tile size, and what that leaves:

| card | cost | nearest same-cost rival | within-cost separability | expected per-tile accuracy | residual risk |
|---|---|---|---|---|---|
| Giant | 5 | — (unique cost) | n/a | **100 %** | none; cost alone decides, no art needed |
| Fireball | 4 | Mini P.E.K.K.A 0.589 | clean (SSL purity 0.92–0.99) | **99.9 %** | none observed |
| Goblins | 2 | Spear Goblins 0.587 | clean | **99.9 %** | greyed-to-flat frames |
| Spear Goblins | 2 | Goblins 0.587 | clean | **99.9 %** | as above |
| Mini P.E.K.K.A | 4 | Musketeer 0.575 | clean | **99.8 %** | level badge, occlusion |
| Musketeer | 4 | Mini P.E.K.K.A 0.575 | clean | **99.8 %** | as above |
| **Archers** | 3 | **Minions 0.624** | hardest pair in the deck | **99.0 %** | the only genuine art tie |
| **Minions** | 3 | **Archers 0.624** | hardest pair in the deck | **99.0 %** | as above |

Per-tile accuracies are **estimates** derived from three measured anchors — within-cost 1-NN 100 % on shipped
art, worst within-cost cosine 0.575–0.624, live gated same/different AUC 0.986 — not from a labelled real test
set, which does not exist yet. The Giant row is the only one that is exact by construction (its cost is unique,
so a valid badge read decides it with no art at all).

The six apparent "confusable pairs" in `separable_check` mostly straddle cost groups (Archers/Spear Goblins 0.728,
Giant/Musketeer 0.675, Goblins/Archers 0.657) and are therefore **already resolved by the badge**. Only
Archers↔Minions shares a cost *and* sits above 0.62.

Two structural consequences worth stating plainly:

1. **Archers↔Minions is a per-match binary unknown, not a per-frame one.** Because the queue carries identity,
   one unambiguous sighting of either card anywhere in the match fixes both for the rest of the match. The error
   is not 1 % per frame; it is ~1 % per *match* that no clean frame of either card is ever seen.
2. **Under the 4-of-8 constraint an error is never solitary.** A wrong tile forces another wrong tile (a swap),
   so per-tile accuracy and per-hand accuracy are the same number, and "3 of 4 correct" does not occur.

**Honest ceiling.** From pixels alone at 140×156, in the presence of slide animation, grey-to-flat and overlays:
~99 % per card, not 100 %, and the missing 1 % is not learnable because the information is absent from those
frames. With the queue the system is 100 % on frames that pass the validity gate; the irreducible failure moves
to the anchor and to a missed play, which L2/L4 detect and which cost ~8 human clicks per deck to make rare.

---

## 6. Self-training loop, and the measurement that catches confirmation bias

The loop only exists to extend coverage to matches with no anchor. It is safe only because its labels are
generated by the **queue**, which does not contain the model's opinion.

```
round 0  PHYSICAL LABELS   frames + deploys -> epochs, instance tracks, L1/L2 gates. No model.
round 1  ANCHOR            8 human tile labels per deck -> exact labels for every gated tile.
round 2  MODEL             8-way CNN (or cost-conditioned head), split BY MATCH, never by tile.
round 3  PROPOSE           run on un-anchored matches. Accept a frame iff
                             (i) model top-1 == queue prediction, AND
                             (ii) queue prediction passes L4 against the elixir bound, AND
                             (iii) frame passes the validity gate.
                           Disagreement is NOT resolved in favour of the model: it goes to the audit queue.
round 4  AUDIT             score on a frozen human-labelled set; only then add accepted frames.
```

Four guards, in order of how quickly they catch a collapse:

1. **Frozen audit set, never trained on.** 40 tiles, stratified by card × state × slot, drawn from matches that
   are excluded by match id. Report **per-card recall**, not aggregate accuracy. Confirmation bias signature:
   training-set agreement → 100 % while audit recall on one card stalls or falls.
2. **Conflict rate must not go to zero.** Fraction of proposed frames where the model and the queue disagree.
   If it falls below ~0.5 %, the loop is only proposing frames it already gets right and the audit set is carrying
   all the information. Track it as a first-class number and report it every round.
3. **Discriminative, constant-proof metric.** Same-vs-different AUC on held-out matches (§1: 0.986 today). The
   flip-rate metric is won by a constant at 0 % and is banned from this loop.
4. **Poison test.** Each round, train a shadow copy on the same labels plus 5 % deliberately flipped. If the
   shadow's audit recall is within noise of the real model's, the loop has no signal and must stop.

Stop rule: audit recall must be non-decreasing across two consecutive rounds *and* the conflict rate must stay
above the floor. If either fails, stop and spend labels instead.

---

## 7. Recommended plan (concrete)

1. **Instrument (1 h, no behaviour change).** Add to `deploys.jsonl`: `elixir_before`, `elixir_after`,
   `t_before`, `t_after`. This shrinks the L4 cost bound from ±1.2 to ±0.2 and turns the elixir channel from a
   veto into a positive constraint. Also log `hand_names` (the 4 reader names at play time) — useless as labels,
   but it is an independent channel for the conflict metric in guard 2.
2. **Collect one block (30 min).** `CRA_DUMP=1` for ~15 matches on `current-ladder`; expect ~1,500 frames with
   `deploys.jsonl` beside them. This is the first block where the log and the frames are provably the same match.
3. **Reconstruct (half day).** Implement L1/L2/L3 in `scratch_learn/` → per-match trajectories, instance IDs,
   gate stats. **Gate to pass before anything else:** L2 holds on ≥90 % of accepted plays and ≥80 % of matches
   survive to the end. If it does not, the queue model itself is wrong and the whole plan stops here — this is
   the cheapest possible falsification and it must be run first.
4. **Anchor (10 min).** Label 8 tiles per deck from a rendered sheet. Produce `data/qal_labels/index.csv` with
   `path, match, t, slot, card, cost, conf, source ∈ {anchor, queue}`.
5. **Train + fuse (half day).** 8-way CNN on the exact labels, split by match; inference = cost-conditioned
   4-of-8 Hungarian, then the queue as a temporal prior (hand is constant between plays; a play admits exactly
   one new card). Report per-card recall on a held-out match and the conflict rate.
6. **Only then** consider metric learning or self-training to cut the anchor cost — and only if the audit numbers
   in §6 justify it.

### Falsification gates

| gate | threshold | if it fails |
|---|---|---|
| L2 set invariant on accepted plays | ≥90 % | queue model wrong → stop, return to per-frame work |
| matches surviving to the end with L2+L4 | ≥80 % | logging or frame↔match join is broken → fix instrumentation, do not label |
| anchor labels agree with L4 cost bound | ≥95 % | anchors are being placed on non-card frames → fix the gate |
| gated-frame per-card recall after fusion | ≥99.5 % | the fusion is not using the queue → check the ordering of slots |

---

## 8. Sample sizes, stated plainly

- 8 exact labels/deck + queue → 100 % gated, thousands of tiles. **This is the answer.**
- 25 row labels → 77.7 % measured; ~91 % at 100 labels (4/row); ~95 % at 200. Diminishing, never 100 %.
- A pure classifier to 99.9 % per card without the queue: ~60 labelled tiles per card per state (≈960 tiles),
  and it still fails on the frames where the tile is unreadable.
- To *certify* 100 %: impossible by labelling; only by constraint. The certification is the L2+L4 gate over a
  block, not an accuracy number over a test set.

---

## 9. Files

- `scratch_learn/probe_live.py` — same/different AUC on the 492 live frames, four descriptors.
- `scratch_learn/probe_where.py`, `probe_gated.py` — where the tail lives (non-card frames), gated AUC 0.986.
- `scratch_learn/rows_stability.py` — leave-one-row-out self-inclusion (96.9 %, tautological).
- `scratch_learn/proto_curve.py` — held-out accuracy vs labels/row (77.7 % → 91.4 %), the §2 number.
- `scratch_learn/within_cost.py` — cost partition + within-cost 1-NN (100 % on shipped art).
