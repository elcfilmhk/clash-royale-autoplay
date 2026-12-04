# Reading the hand: what works, what does not

The bot has to know which card sits in which hand slot. Every strategy decision depends on it, and so does
every deploy (a tap aimed at "Knight" is a wasted tap if that slot holds something else).

This note records the measurements, because three plausible approaches were tried and **all three failed**, and
without this record the next person will try them again.

## The measurement

Ground truth: a Clash Royale deck holds **one copy of each card**, so any four-card hand must contain **four
distinct names**. A reader that returns a duplicate is provably wrong. That gives a free accuracy signal with no
labelling.

Twelve frames were extracted from recorded matches (`runs/videos/*.mp4`, 45 s and 90 s into each) into
`shots/hand_eval/`. The test is: how many frames produce four distinct cards?

| reader | frames with a valid hand |
|---|---|
| current colour-histogram matcher (fixed slots 200/340/480/620) | **1 / 12** |
| same, geometry swept (offset, cy, window size) — best of 324 combinations | **7 / 12** (offset +40, cy 1210) |
| OpenCV normalised correlation, deck-screen templates, 3 offsets | **2 / 12** |
| OpenCV colour correlation, deck-screen templates, 5 scales × 9 crops | **4 / 12** |
| official card art (RoyaleAPI PNGs) as templates | **0–1 / 12** |

Typical failures:

```
['Musketeer', 'Musketeer', 'Musketeer', 'Musketeer']
['Knight', 'Knight', 'Knight', 'Knight']
['Arrows', 'Arrows', 'Fireball', 'Fireball']
```

## Why the art-based approaches fail

The card art in the **hand** is not the same picture as the card art on the **deck screen** or in the asset pack:

* the hand shows a zoomed, differently cropped portion of the artwork;
* it is overlaid with a cost badge, a level strip and a dark vignette;
* it is roughly 140 × 160 px, where the deck screen art is 132 × 156 with a different frame;
* at that size an 8-way colour histogram has less discriminating power than the framing differences between
  two cards of the same cost.

Measured similarity between the deck-screen templates is 0.28–0.54 (and the two closest are **Minions ↔
Mini P.E.K.K.A at 0.54**, which is exactly the pair that keeps being confused). Top-1 scores on real hand crops
are 0.27–0.45 with margins of 0.05–0.2 — that is guessing, not reading.

## What this means in practice

* The `ready` / confidence fields on each hand entry cannot be trusted for identity, only for *playability*
  (greyed card, empty slot).
* Decisions taken on a duplicated read are wrong, so the runner resolves ambiguity by keeping the
  highest-confidence slot for each name and marking the rest unplayable for that decision. Dropping the frame
  entirely was tried first and froze the bot completely (162 consecutive skips, zero deploys).
* Reporting a made-up name is worse than reporting none: a mis-identified slot still taps, but in the wrong
  place, which is what "it does not put the card where I tapped" actually was.

## The two viable routes left

1. **Hand-native templates.** Crop the 4 slots from a handful of real battle frames, label them once (each frame
   is 4 cards out of a known 8), average each card's crops into a template and match against those instead of
   the deck screen. This is the approach that fixed deck capture — positional templates cropped from the same UI
   at the same scale. It needs **4–6 labelled frames**, i.e. one short diagnostic match.
2. **Cost-only policy.** Stop identifying cards. Read the cost badge per slot (a single digit, far easier than
   art) and run the cheapest-affordable cycle, which is v6.3 — the best live policy we have (3 straight wins,
   40 % overall). Identity is only needed for "play the Giant" and "spell this cluster", both of which have to
   be switched off in that mode.

Route 1 restores the full strategy; route 2 unblocks play today, at the cost of the win-condition logic.

## Slots and taps (separate problem, already fixed)

Slot centres were measured by tapping across the bar in a live battle (`tools/calibrate_hand.py`): the hand
advanced at x = 140, 200, 340, 480, 620, i.e. four cards **140 px apart** at 200/340/480/620, with x≈140 being
the next-card preview. The constants used before were 272/414/556/698 — about **+75 px from every card**, which
is why taps landed in the gaps. Deploy is now tap-tap only (click the card, click the field); drag is gone.
