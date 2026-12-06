# Reading the hand: what works, what does not

The bot has to know which card sits in which hand slot. Every strategy decision depends on it, and so does
every deploy (a tap aimed at "Knight" is a wasted tap if that slot holds something else).

This note records the measurements, because the first version of it drew the wrong conclusion from a
**geometry bug**, and without this record the next person will repeat it.

## The measurement

Ground truth: a Clash Royale deck holds **one copy of each card**, so any four-card hand must contain **four
distinct names**. A reader that returns a duplicate is provably wrong. That gives a free accuracy signal with no
labelling.

Twelve frames were extracted from recorded matches (`runs/videos/*.mp4`, 45 s and 90 s into each) into
`shots/hand_eval/`. The test is: how many frames produce four distinct cards? Reproduce with
`python tools/eval_hand_reader.py`.

## The bug that invalidated the first results

The first table below was measured with the slot centres at **200 / 340 / 480 / 620**. Those are not card
centres — they are the cards' **left edges**. Averaging the 12 frames and profiling the card-body band
(y 1150–1260) shows four bright plateaus separated by dark gaps:

```
card 1 body x 200-312 (centre 256)     gap at x 320
card 2 body x 328-464 (centre 396)     gap at x 472
card 3 body x 480-608 (centre 540)     gap at x 616
card 4 body x 624-716 (centre 676)
```

and the card's vertical span is **y 1112–1268**. Every crop was therefore half a card to the left, and every
identity measurement taken with it was measuring a mis-aimed crop, not the artwork.

Why the earlier calibration missed it: `tools/calibrate_hand.py` sweeps *taps* across the bar, and **any tap
inside a card plays it**. A tap sweep can tell you a card is somewhere near a column; it cannot tell you where
the card's centre is. The 60 px error survived every deploy probe because taps still landed on a card.

## Results, corrected geometry vs the old one

| reader | old centres 200/340/480/620 | corrected 256/396/540/676 |
|---|---|---|
| live colour-histogram matcher (`cards_hist`) | 1 / 12 | **7 / 12** |
| deck-screen art, normalised correlation (`cards`) | 1 / 12 | **5 / 12** |

The old "best of 324 geometry sweeps = 7/12" row was the sweep rediscovering the offset; the corrected fixed
centres reach the same number without a sweep.

So the hand *is* readable — the conclusion "identity is unmeasurable" was wrong, and it was wrong for a
mechanical reason.

## Distinct-assignment decoding

The four slots always hold four **different** cards, and that constraint is free information the matcher was
throwing away. Instead of reading each slot independently (which is what produces `Knight, Knight, Knight,
Knight`), score every slot against every card and pick the best **injective** assignment — 8·7·6·5 = 1680
permutations, trivial to brute-force. Duplicates become impossible by construction, and the duplicate-hand
guard in `runner.py` becomes unnecessary.

## Hand-native templates (next step)

Deck-screen art still transfers imperfectly: the hand shows a zoomed crop of the artwork with a cost badge and
vignette on top, so top-1 scores on hand crops are 0.27–0.45 with margins of 0.05–0.2, and the closest
template pair is **Minions ↔ Mini P.E.K.K.A at 0.54**. Templates cropped from the hand itself remove that
mismatch — the same trick that fixed deck capture.

`tools/build_hand_templates.py` does this offline, with **no match required**:

```
python tools/build_hand_templates.py --sheet    # 48 crops from 12 frames -> 8 clusters, one image to label
python tools/build_hand_templates.py            # build templates from data/hand_cluster_labels.json + evaluate
python tools/build_hand_templates.py --write    # write data/hand_tpl.npz only if the gate passes
```

The 48 crops cluster into 8 groups, so **8 labels** are needed, not 48. Automatic labelling of the clusters
against deck art was tried and is not good enough (5 distinct labels out of 8, margins ~0.01), and self-training
on the matcher's own confident reads did not improve on 7/12 — so the labels have to come from a human or a
working vision call. The gate is the same free test: **≥ 11 / 12 frames with four distinct cards**, else the
templates are not written.

## Cost-only policy (the fallback, unchanged)

Stop identifying cards. Read the cost badge per slot (a single digit, far easier than art) and run the
cheapest-affordable cycle, which is v6.3 — still the best live policy measured (3 straight wins, 40 % overall).
Identity is only needed for "play the Giant" and "spell this cluster", both of which are off in that mode.

## Slots and taps

`autoplay/senses.py` now carries the measured centres **256 / 396 / 540 / 676 at y 1190**, and the readiness
crop is the card body (x ± 55, y ± 45) rather than a half-card. Deploy is tap-tap only (click the card, click
the field); drag is gone. If the UI ever shifts, re-measure by **profiling the frames**, not by tapping.

## Card control, measured against the game's own indicator (2026-12-04)

Holding a card over the arena makes Clash Royale draw a placement indicator at the cell it will use. Screenshotting
while the finger is still down, and diffing against a frame taken *before* the press, isolates that indicator
without needing to know its colour.

Across six recorded matches, **56 deploys** have a paired before/after reading:

| | before correction | after correction |
|---|---|---|
| median | 20.0 px (0.48 tiles) | **13.1 px (0.31 tiles)** |
| within one tile | 42 / 56 | **55 / 56** |

Per-deploy: **36 improved, 19 worse, 1 tie** (sign test p = 0.030). So closed-loop correction helps, but it is not
the clean win the first write-up implied, and 48 of 56 readings sit at or below the 22 px break, i.e. many never
needed correcting at all.

**Two limits, stated plainly.** (1) This is self-referential: the same blob detector sets the target, is corrected
against, and scores the result, so it demonstrates self-consistency with the game's indicator, not independently
verified spawn positions. (2) The unit-spawn audit in the same runs disagrees by an order of magnitude, but that
instrument cannot see roughly half the spawns, so it is not a usable referee either. External ground truth is the
next thing to build.

Reproduce the hand-reader numbers with `python tools/eval_hand_reader.py` (frames are committed under
`docs/evidence/hand_eval/`). On those 12 frames: argmax 7/12 valid, assignment 12/12 valid by construction,
**9/12 ambiguous** (best vs second-best hand within 0.15).
