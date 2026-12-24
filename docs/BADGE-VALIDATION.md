# Badge-cost model: independent validation

**Verdict: not reliable enough to use as a hard constraint.** On the 2026-12-13 block the badge
reader (`data/badge_costs.npz`) fails every test that does not assume it is right:

* the 4-slot cost multiset changes between consecutive frames **65.6 %** of the time even when the
  hand provably did not change (elixir flat, no decision nearby);
* the one necessary condition that must hold for a correct reader — *the card about to be played
  appears in the hand* — is met on **59.6 %** of pre-play frame reads, **below the 73.1 % chance
  rate** (p = 0.002);
* the per-slot cost distribution is nowhere near the deck's, and the error is a one-way collapse
  onto **cost 2** (37.6 % of reads vs 25 % expected).

The evidence that originally supported the model (cluster sizes match 2:2:3:1 within 0.07; the
smallest cluster voted 92/92 for Giant) is a *marginal* test. A reader that assigns cost 2 to every
third slot can still reproduce the deck's proportions and still separate the single cost-5 card in
the training frames. Neither test checks the label attached to an individual frame.

## Data

| item | value |
|---|---|
| matches / decisions in `~/.hermes/cra/daily/2026-12-13.out` | 5 / 96 |
| confirmed plays (next `elixir_before` dropped > 0.5) | 43 |
| battle frames with a readable elixir bar (800×1340) | 384 |
| slot reads scored | 1 536 |
| deck | spear-giant: cost multiset `{2,2,3,3,4,4,4,5}` |

Frames map to matches by chronological order (dir mtime = match start, five dirs = five matches) and
the frame clock is confirmed against the log by fitting the elixir series (mean |err| < 0.01; the
frame clock runs ~0–1.5 s behind the decision clock). All tests below are written so that a ±1.5 s
clock error cannot flip their sign: slices end ≥1.5 s before and start ≥2 s after a play.

## 1. Per-slot cost distribution (the bias)

Expected per-slot marginal = deck composition, because a card visits every slot as the hand cycles.

| cost | expected | observed | slot 0 | slot 1 | slot 2 | slot 3 |
|---|---|---|---|---|---|---|
| 2 | 25.0 % | **37.6 %** | **50.0 %** | 36.5 % | **53.4 %** | 10.4 % |
| 3 | 25.0 % | **21.0 %** | 16.4 % | **7.0 %** | 20.6 % | **40.1 %** |
| 4 | 37.5 % | **29.4 %** | 29.4 % | 26.0 % | **14.8 %** | **47.1 %** |
| 5 | 12.5 % | 12.0 % | 4.2 % | **30.5 %** | 11.2 % | 2.3 % |

χ²(slot × cost vs deck marginal, 9 dof) = **606.5**. The marginals being "about right" overall hides
a per-slot bias of ±25 points; 2 is over-assigned, 4 under-assigned, and 63 % of all cost-5 reads come
from one slot (117/185). Two frames report **two cost-5 slots at once**, which is impossible with a
single Giant.

Read distance to the winning centroid: median 6.57, 19.7 % above 8. The distance does **not** flag
the errors — misreads are as close to a centroid as correct reads, so there is no confidence signal
to threshold.

## 2. Stability with a fixed hand

Between two plays the hand cannot change. Pairs of consecutive frames were kept only when
(a) no logged decision within ±2 s and (b) the elixir reading did **not** drop (a real play drops it
by ≥1.1 reader units). 192 such pairs; **zero** had an elixir drop, so no undetected play occurred.

| measure | result |
|---|---|
| 4-cost multiset identical on consecutive frames | 66 / 192 = **34.4 %** |
| multiset changed (impossible without a play) | 126 / 192 = **65.6 %** |
| same value in the same slot | 73.2 % |

Two of every three consecutive readings disagree about what cards are in hand.

## 3. Mechanism: the greyed-overlay breaks the digit threshold

Pairing consecutive frames where the art matcher assigns the *same card to the same slot*
(so the displayed digit is identical) isolates the cause:

| appearance | pairs | badge agrees frame-to-frame |
|---|---|---|
| static (same card, same affordability state) | 786 | 646 = **82.2 %** |
| affordability flipped (grey ↔ lit) | 150 | 33 = **22.0 %** |

The reader is stable while the card looks the same and collapses exactly when the card greys out.
`digit_feat` adapts its threshold to the badge's own luminance percentile (`0.72 × p97`); the greyed
overlay lowers that percentile and the threshold starts cutting the glyph, so the cropped bitmap
lands on the cost-2 centroid. This is also why cost 2 is over-assigned: it is the attractor for the
distorted glyphs.

A card is greyed whenever the player cannot afford it, i.e. **most of the hand most of the time**.
The model is therefore blind in the regime it is used in.

Example (match 1, frame t = 14.36, hand = Musketeer · Archers · Mini P.E.K.K.A · Fireball):
the badge reads **4, 2, 2, 4**; the art matcher, the eye, and the play at t = 15.8 (Archers, cost 3)
all say **4, 3, 4, 4**.

## 4. Necessary condition at plays

The played card is by definition in hand, and it is affordable (the bot only plays it), so a correct
reader must report its cost in at least one slot before the play. Pre-play window = `[T-5, T-1.5]`,
entirely before the play under any plausible clock offset.

| played cost | plays | played cost present in the 4 slots |
|---|---|---|
| 2 | 13 | 13 (100 %) |
| 3 | 11 | 7 (64 %) |
| 4 | 13 | 6 (46 %) |
| 5 | 1 | 0 (0 %) |
| **all** | **38 plays / 99 frame reads** | **59.6 %** |

Chance for the same marginals is **73.1 %** (2 000 draws from the model's own pooled cost
distribution, p = 0.002); under a uniform hand from the 8-card deck it is 78.6 / 78.6 / 92.9 / 50 %
for costs 2 / 3 / 4 / 5. The reader does worse than a random assignment, and its "hits" are almost
entirely cost-2 plays matching its cost-2 bias. Per play, at least one frame hits 26/38 (68 %); only
20/38 hit in *every* pre-play frame.

The hand's cost multiset must change by exactly one card at a play. Measured overlap between the
last pre-play and first post-play multiset:

| overlap | 0 | 1 | 2 | 3 (correct) | 4 (no change seen) |
|---|---|---|---|---|---|
| plays | 3 | 7 | 13 | 9 | 6 |

Only 9/38 transitions look like a single card being swapped.

## 5. What this means for the repo

* `tools/build_hand_dataset.py:badge_cost(...) == cost` is not an independent check — it is a filter
  that keeps the ~59 % of plays on which the badge happens to agree, and drops the rest. The
  surviving label set is biased toward cost-2 cards and toward the frames where the badge was right;
  the slot label for those same tiles comes from art differencing on the same frames.
* `tools/hand_clusters_cost.py` scores cluster "cost purity" **against the badge**, so the 90 %
  purity it can reach says nothing about clustering — it measures agreement with a noisy label.
* `tools/cost_aware_gate.py` and any downstream use of `badge_cost` as a hard constraint inherit
  this error rate.

The model can be salvaged without retraining the clustering: the centroids are fine, the *feature*
is broken on greyed cards. Normalise inside the badge (find the purple teardrop by hue, Otsu on its
interior) before the 20×20 resize, or use `tools/number_onnx_probe.py`. Acceptance bar for any
replacement, using this validator: ≥95 % frame-to-frame multiset stability on static hands and a
necessary-condition hit rate at or above the deck null.

## Commands used

```bash
cd /Users/jerryho/.hermes/cache/scratch/cra
env -u PYTHONPATH PYTHONPATH=. /opt/anaconda3/bin/python3 analysis/validate_badge_costs.py
```

`analysis/validate_badge_costs.py` recomputes every number above from
`~/.hermes/cra/daily/2026-12-13.out`, `/tmp/cra-daily/runs/frames/*/manifest.jsonl` and
`data/badge_costs.npz` (read-only; no bot code is imported beyond `autoplay.senses` for SLOTS, the
elixir reading and the art-matcher pairing used in §3). Intermediate JSON:

```bash
env -u PYTHONPATH PYTHONPATH=. /opt/anaconda3/bin/python3 analysis/validate_badge_costs.py > /tmp/cra-daily/badge_final.json
```

## Caveats

* The art matcher behind §3 is not ground truth; §3 only uses it to pair *the same card between two
  frames*, where a wrong identity is symmetric and cannot manufacture the 82 % → 22 % drop.
* 38 of 43 confirmed plays have a usable pre-window (the five that do not include the opening play
  at t ≈ 1.9 s, where no earlier frame exists).
* One block, one deck. The bias mechanism (greyed cards) is deck-independent, but the exact cost-2
  share is specific to this capture.
