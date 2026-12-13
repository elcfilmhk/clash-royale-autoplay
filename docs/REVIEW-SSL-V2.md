# Review — self-supervised hand embedding v2 (`tools/ssl_hand_embed.py`)

**Claim under review:** the v2 InfoNCE embedding beats the shipping matcher; on 4 clips / 1,340 tiles the
tile-identity flip rate is pixels 23.7 %, matcher 18.6 %, embed 11.0 % (`tools/ssl_embed_eval.py`).

**Verdict: DO NOT ADOPT.** The 11.0 % number reproduces exactly, but it does not mean what the claim says.
The eval set is 75 % training data, the scoring metric is won outright by a zero-information constant, the
clusters are organised by "greyed vs affordable" and colour — not by card identity — and on the actual
deployment domain (live 800×1340 screencaps) the encoder can no longer tell different cards apart.

Everything below was run against `data/hand_ssl.pt` (mtime Dec 13 12:31) with the repo's own interpreter
(`OMP_NUM_THREADS=1`). Scripts are in `scratch_review/`. No bot code was modified.

---

## 1. Leakage — CONFIRMED, 3 of the 4 "held-out" clips were trained on

`ssl_hand_embed.py:93-95`:

```python
files = sorted(glob(...))[-a.n:]
hold = set(files[::4])
train_files = [f for f in files if f not in hold]
```

`ssl_embed_eval.py:35` does **not** use `hold` at all — it just takes `sorted(glob(...))[-a.n:]`. So training
and eval pick their sets independently and inconsistently. With the default `--n 20`, `hold` is
`files[::4]` = 5 clips, and the eval `--n 4` takes the **contiguous tail** of all 919 clips:

| eval clip (last 4) | trained on? |
|---|---|
| `092307_1_web.mp4` | held out ✔ |
| `092307_2_web.mp4` | **trained** |
| `092647_1_web.mp4` | **trained** |
| `092906_1_web.mp4` | **trained** |

This is structural, not an unlucky pick: `files[::4]` samples every 4th clip from the tail, while eval takes
the last 4 consecutively, so at most one eval clip can ever be held out — checked for `--n` = 20, 16, 8, 4,
always **1/4 held out / 3/4 trained**. The claim "4 held-out clips" is false. `hold` even shifts with `--n`,
so there is no stable holdout at all.

The eval does load the same file training saves (`data/hand_ssl.pt` both sides), so the *model* is the right
one; but that model was fit on three of its four test clips.

**Clean re-run (my own disjoint split, 16 train / 4 eval clips, `scratch_review/clean_retrain.py`):**
`embed 12.2 %` vs `shipping matcher 15.8 %` on never-seen clips. So leakage inflated the embed number a
little (11.0 → 12.2) and the matcher number a lot (18.6 → 15.8), but it did **not** flip the sign: the embed
is genuinely a few points more temporally stable. It is not the 2× the headline implies.

## 2. Gameability — the metric is won by a constant; the embed LOSES to it

`sll_embed_eval.py` counts how often a tile's cluster id changes between consecutive frames. That metric is
maximised by any predictor that does not change — so the baselines are not "controls", they are free wins:

| predictor (n=8, 3,500 tiles, 875 frames) | flip rate |
|---|---|
| (a) always one cluster | **0.0 %** |
| (b) copy previous frame's cluster | **0.0 %** (identical by construction) |
| (c) per-slot majority cluster (optimistic, fit on same data; majority slots = 4,1,2,3) | **0.0 %** |
| (c′) per-slot majority matcher card | **0.0 %** |
| pixels k-means | 23.0 % |
| matcher (per-slot argmax) | 19.7 % |
| **embed** | **10.5 %** |

**Plainly: the embed's 11 % is not better than (a), (b) or (c) — it is worse than all three, which sit at 0 %.**
A model that emits one cluster forever scores a perfect 0 % flip rate and carries zero identity information.
The metric rewards collapse. It cannot, by itself, show the embedding "beats the matcher", because the
degenerate model beats both.

Worse, the "matcher" column in the shipped eval is **per-slot argmax on 68×80 crops** — the matcher's
known-broken configuration. The shipping reader (`autoplay/senses.py:129-136`) uses injective
`cards_hist.assign()` on 136×156 crops. Measured properly on the same frames:

| matcher variant | flip rate | duplicate-hand frames |
|---|---|---|
| per-slot argmax (what the eval used) | 19.7 % | 314 / 875 (36 %) |
| **shipping injective `assign()`** | **16.0 %** | **0 / 875** |

So the true matcher moves from 18.6 % → 16.0 %, and on the 72 % of frames the bot does not flag ambiguous
(`hand_gap ≥ 0.15`) it is **11.0 % vs embed 8.4 %**. The honest gap is ~3–4 points, not ~8.

## 3. Domain shift — the encoder fails on the deployment domain (main adoption risk)

Training tiles are 420×704 video crops (68×80 at x=138/210/283/355, y=625). Deployment is 800×1340 live
screencaps (140×156 at x=256/396/540/676, y=1190 — exactly the shipping `senses.SLOTS`). The live dirs
`/tmp/cra-daily/runs/frames/*/` are populated (992 tiles from 5 matches), so this was testable, not skipped.

**(a) Same content at the two scales does not land together.** Take a video frame, bilinear-upscale the whole
frame to 800×1340, crop the live geometry, embed. Content is identical; only resampling differs:

| comparison | mean cosine |
|---|---|
| same tile, same scale (video↔video) | 0.993 |
| **same tile, video vs upscaled-live** | **0.706** (median 0.747, min 0.120) |
| different card, same scale (control) | 0.428 |

**(b) Real cross-scale identity is below chance.** Matching live tiles to video tiles by the (independent)
matcher's card name on confident tiles: same-name cosine **0.607** vs different-name **0.659**,
AUC **0.437** (i.e. *worse* than a coin flip). Live→video 1-NN card-name agreement **23.4 %**.

**(c) On live frames the embedding compresses and stops discriminating.** Running the encoder on the live
domain directly:

| live 800×1340 | value |
|---|---|
| embed flip rate | 18.6 % |
| shipping matcher flip rate | 30.4 % |
| NMI(embed cluster, shipping card) | 0.219 (video domain: 0.389) |
| embed cosine, **same** card consecutive frames | 0.992 |
| embed cosine, **different** cards same frame | **0.935** |
| AUC same-vs-diff | 0.948 |

On video, different cards sit at cosine 0.43; on live frames they sit at 0.935 — the discriminative margin
collapses from 0.56 to 0.057. The encoder still orders them slightly but no longer separates them. **This is
the main adoption risk: it is trained only on the 420×704 domain and does not transfer to the 800×1340 frames
it would actually run on.** A model retrained on video tiles cannot be dropped into `senses.read()`.

## 4. Cluster collapse — clusters are affordability/colour, not cards; one is empty-slot background

`--n 8` cluster sizes: `[297, 789, 782, 438, 467, 299, 379, 49]`. Composition (top card / purity against
per-slot argmax matcher labels; mean saturation, grey fraction):

| cluster | size | top card (purity) | mean sat | grey-frac |
|---|---|---|---|---|
| 0 | 297 | Mini P.E.K.K.A (0.43) | 0.78 | 0.03 |
| 1 | **789** | Giant (0.71) | **0.11** | **0.86** |
| 2 | **782** | Giant (0.24) | 0.23 | 0.58 |
| 3 | 438 | Fireball (0.92) | 0.30 | 0.23 |
| 4 | 467 | Musketeer (0.27) | 0.32 | 0.41 |
| 5 | 299 | Fireball (0.99) | 0.23 | 0.66 |
| 6 | 379 | Spear Goblins (0.26) | 0.31 | 0.33 |
| 7 | **49** | — | 0.45 | 0.00 |

- Clusters 1 and 2 hold **1,571 / 3,500 = 45 %** of all tiles and are defined by *greyness* (the "can't
  afford it" dimming): 86 % and 58 % low-saturation. That is the affordability axis the augmentation in
  `to_tensor` was supposed to remove — it jitters exposure/contrast but never desaturation, so greyed cards
  stay a dominant mode. These two giant clusters are why the flip rate is low: affordability state is stable
  frame-to-frame.
- Only Fireball separates cleanly (clusters 3 and 5, purity 0.92/0.99). The other four cards merge.
- **Cluster 7 (49 tiles) is a non-card region:** a solid green empty-slot / background (vision-confirmed from
  `scratch_review/montage_n8.png`; the matcher mislabels it "Spear Goblins"). At `--n 4` this is the pair of
  17-tile clusters. Blank/empty-slot frames therefore score as perfectly stable.
- NMI(embed cluster, confident shipping card) = **0.389**; purity of the seven sizeable clusters is
  `0.24–1.00` with five below 0.4. The clusters are *not* one-per-card.

Note the eval fits k-means on the eval tiles themselves (transductive), so cluster ids have no cross-run
meaning; "cluster 4" is not a stable card between runs.

---

## Falsification summary

| attempt | result |
|---|---|
| reproduce headline | exact (23.7 / 11.0 / 18.6) |
| leakage inspect | **3/4 eval clips trained on** — claim "4 held-out" false |
| clean disjoint retrain | embed 12.2 % vs shipping 15.8 % — sign holds, size inflated |
| constant predictor | 0.0 % — metric is gameable; embed is worse than a constant |
| copy-previous / slot-majority | 0.0 % — same |
| correct matcher (`assign`, 136×156) | 16.0 % overall, 11.0 % on confident frames |
| same card at two scales | 0.706 vs 0.993 same-scale; cross-scale AUC 0.437 — **fails** |
| live-domain discrimination | different cards cos 0.935 vs video 0.43 — **fails** |
| cluster purity / collapse | NMI 0.389, 45 % of tiles in greyed clusters, 1 background cluster — **fails** |

## What is actually true

- The embedding is a **few points more temporally stable** than the shipping matcher on a clean split
  (12.2 % vs 15.8 %; 8.4 % vs 11.0 % on confident frames). That is a real but modest effect.
- It is **not** a card reader: its clusters track brightness/affordability, only Fireball is cleanly
  separated, and the largest clusters merge several cards.
- It **does not transfer** to the 800×1340 live domain: identical content drops to cos 0.71, and on live
  frames different cards are nearly indistinguishable (cos 0.935 vs 0.43 on video).
- The 11.0 % headline is produced by (i) evaluating on mostly-trained clips, (ii) a metric that a constant
  model wins at 0 %, and (iii) a matcher compared in its known-broken argmax configuration.

## Verdict: **DO NOT ADOPT.**

Replacing the shipping matcher with this file would trade a duplicate-free, card-scored injective reader for
a clusterer that is only marginally more stable, is not card-aligned, and was never validated on the frames
the bot sees. The stability edge is real but small; the identity and domain failures are disqualifying.

If this line is worth pursuing, the minimum bar before re-review:
1. Fix the split: hold out by *clip* with an explicit disjoint list eval reads (today eval ignores `hold`).
2. Replace the flip-rate metric with a discriminative one that a constant cannot win — e.g. same-vs-different
   card AUC plus temporal stability, gated on the shipping `assign()` labels.
3. Retrain (or fine-tune) on 800×1340 live tiles and report the live-domain same-vs-different cosine margin;
   require it to stay near the video-domain 0.43, not the current live 0.935.
4. Break the greyed/affordability mode: desaturation jitter in augmentation, or cluster on a colour-normalised
   crop — otherwise two clusters will keep absorbing 45 % of tiles.
