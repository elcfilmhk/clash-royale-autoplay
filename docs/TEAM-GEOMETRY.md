# Hand-tile vs card-art geometry

Measurements taken 2026-12-13 against `data/card_assets_150/*.png`, the recordings in
`~/.hermes/cra/videos/2026-12-13/` (420x704) and the live screenshots in `shots/` (800x1340).
Scripts: `scratch_geo/*.py`. Nothing under `autoplay/` was modified.

**Headline.** The reader is cropping the wrong rectangle in *two* independent ways, and together they
explain most of the identity failure:

1. **Height.** It takes 96 of the card's 163 rows (live) / 60 of 86 (video), so the bottom 30-41% of
   every card — including the elixir badge — is never seen, and the strip that survives is stretched
   1.29x vertically into a 0.876-aspect frame.
2. **Pitch.** The hand's card pitch is 142.25 px live and 75 px at 420x704, not the 140 / 72 the code
   assumes. Slot 4 sits 8.5 px (live) or 16 px (video) off centre, i.e. 6-24% of the card width.

Fixing both moves the per-tile decision margin from a median of 0.08 to **0.20** and cuts
frames-with-an-impossible-duplicate-hand from **34/49 to 13/49**. The affine that carries the
150x180 asset onto the tile is a single global similarity (s = 1.857, isotropic to 0.4%): there is
**no per-card art zoom to recover**. SIFT/ORB affines must not be used at this resolution — they
return a confident, consistent, wrong answer (§3). What is left after the crop fix is photometric
(the unaffordable state is darker/blurrier) and resolution: a 70x86 tile is 6,020 px, a live one
21,679 px.

---

## 1. The three renderings and their true boxes

Measured by walking pixel values across the card border (the border is a 3-4 px dark frame plus a
bright highlight, so the edge is unambiguous to +-1 px), and cross-checked by finding the dark
border columns across the whole hand band. `scratch_geo/probe10.py`, `probe11.py`.

| source | card boxes (x0..x1) | size | aspect | pitch | centres | y |
|---|---|---|---|---|---|---|
| live 800x1340 — `shots/btl40.jpg`, `cal.jpg`, `battle_now.jpg` all agree | 192-324, 334-466, 477-608, 619-750 | 133 x 163 | 0.816 | **142.25** | 258 / 400 / 542 / 684 | 1112..1275 |
| video 420x704 | 101-168, 176-243, 251-318, 326-393 | 68 x 86 | 0.79 | **75** | 135 / 210 / 285 / 360 | 583..669 |
| asset `card_assets_150/*.png` (alpha bbox) | 9..139 | 130 x 159 | 0.818 | — | — | 10..169 |

The three aspects agree (0.79-0.82) within the +-1 px of the measurement: the game draws one card
front at three sizes, and the video box is 0.505x the live box (420/800).

Border columns, live: `192-195, 320-324, 334-338, 462-466, 477-480, 605-608, 619-622, 747-750`.
Border columns, video: `101-102, 168-169, 176-177, 243-244, (251), 325-326, 392-393`.

So the constants in use are wrong twice over:

| | code assumes | measured | slot-4 error |
|---|---|---|---|
| live pitch / centres | 140, `256 + 140*i` | 142.25, `259 + 142*i` | **8.5 px = 6.4% of width** |
| video pitch / centres (`SLOTS_VID`) | ~72, `138/210/283/355` | 75, `135/210/285/360` | **5 px at slot 3, and 16 px if the crop is built from a 70-pitch** |

A 6-16% horizontal mis-centre is a systematic scale error the size of the whole decision margin, and
it lands mostly on slots 3-4 — which is why hand reads were worst on the right-hand cards.

Card vertical position is stable: over 196 video tiles the top frame line sits at row `3.57 +- 1.39`
of the crop and the bottom at `81.3 +- 2.47`; over 30 sampled frames the card's top edge is at
`585 (MAD 0)` and its left edge at `103 (MAD 0)`. There is no per-frame registration problem — the
UI draws the hand at fixed screen coordinates, and a fixed rect is exact.

## 2. What the reader currently crops

`tools/make_label_sheet.py`:

| path | crop taken | fraction of card height | resulting aspect | then resized to |
|---|---|---|---|---|
| live | `(70, 62, 34)` = 140 x 96, y 1128..1224 | **96 / 163 = 59%** | 1.46 | 120 x 137 |
| video | `(34, 40, 20)` = 68 x 60, y 585..645 | **60 / 86 = 70%** | 1.13 | 120 x 137 / 140 x 156 |

`scratch_geo/geometry.png` shows it: the red box (current crop) cuts through the middle of the
artwork and excludes the elixir badge; the green box (measured) encloses the whole card. Two
independent distortions follow: the bottom 30-41% is never seen, and the surviving strip is resized
to a 0.876-aspect frame — a **1.29x vertical stretch**. `separable_check.py` renders 140x156 tiles
that never occur on screen, so a model trained on them learns a framing the device never produces;
and, at 96 px tall, the live crop additionally clips the badge that the synthetic render draws
prominently, so the two disagree exactly where the model is most confident.

## 3. The affine between asset and tile

**Frame-anchored fit (the one that is right).** Map the asset card box (9,10)-(139,169) onto the
tile box: `sx = 130/70 = 1.857`, `sy = 159/86 = 1.849` asset px per tile px — isotropic to 0.4%.
The tile is the *whole* card at one global scale, not a zoomed sub-crop.

**Parametric 4-parameter search** (`scratch_geo/fit4.py`): 80 tiles, `sx, sy` swept 1.55..2.65 in
0.1 steps, translation found by `matchTemplate` at each scale (TM_CCOEFF_NORMED), restricted to
tiles whose best fit beats the runner-up by 15%:

| card | n | sx median | sx MAD | sy median | sy MAD | NCC |
|---|---|---|---|---|---|---|
| goblins | 1 | 1.85 | 0.00 | 1.75 | 0.00 | 0.83 |
| archers | 2 | 1.70 | 0.15 | 1.85 | 0.00 | 0.62 |
| minions | 4 | 1.85 | 0.00 | 1.75 | 0.00 | 0.79 |
| spear-goblins | 4 | 1.85 | 0.00 | 1.75 | 0.00 | 0.83 |
| fireball | 22 | 1.60 | 0.05 | 1.75 | 0.00 | 0.75 |
| giant | 12 | 1.75 | 0.05 | 1.75 | 0.00 | 0.74 |
| mini-pekka | 1 | 1.95 | 0.00 | 1.75 | 0.00 | 0.63 |
| musketeer | 6 | 1.65 | 0.00 | 1.75 | 0.00 | 0.66 |

`sy` is pinned at 1.75 for every card (MAD 0.00), which is the frame result. `sx` varies 1.55-1.95
*per card* and is reproducible within a card (MAD <= 0.05): up to +-12% horizontal anisotropy. This
is a composition difference between the two renders (the hand art is laid out slightly wider), not a
registration error — and at 68 px wide it is at the edge of what the data can resolve. It costs
nothing to absorb (one extra parameter per card) and everything to ignore.

**SIFT/ORB affines are unusable here and must not be trusted.** `scratch_geo/sift_fixed.py`
(CLAHE + SIFT at 4x, ratio 0.75, `estimateAffinePartial2D`) returns `s = 0.451` with MAD
0.001-0.002 on all 39 usable tiles and all 7 cards — a suspiciously exact collapse. It claims the
tile is a 4.7x zoom into the asset, which contradicts the frame geometry (s must be 1.86) and direct
warp NCC (0.77 for the frame warp, ~0.0 for the SIFT warp). With 6-15 inliers on a 68x86
JPEG-softened tile, RANSAC locks onto the *border highlights*, whose width ratio is identical for
every card — hence the same "scale" everywhere. **Do not derive hand geometry from keypoint matches
at tile resolution.**

## 4. Does the crop fix work?

`scratch_geo/paired.py`, 196 video tiles, same matcher throughout (asset warped to the tile box,
grey, zero-normalised correlation over the deck's 8 assets):

| | parent crop 68x60, 72 pitch | parent crop only fixed | **crop + pitch fixed (68x86, 75)** |
|---|---|---|---|
| mean best NCC, all tiles | 0.310 | 0.470 | **0.534** |
| margin mean / median | — | 0.140 / 0.082 | **0.202 / 0.201** |
| tiles with margin < 0.05 | — | 0.40 | **0.15** |
| frames with a duplicate hand (/49) | 34 | 23 | **13** |

NCC of the *correct* card, on the 10 tiles both the parent and the fixed crop agree are confident:
0.313 (parent crop) vs **0.760** (corrected) = **+0.447**. So roughly: crop alone is worth about
half the fix, pitch the other half.

At live resolution (133x163) the same matcher is decisive where the card is in the deck — fireball
0.718/0.710 with margins 0.401/0.378, archers 0.576/0.602 with margins 0.322/0.323, giant 0.606-0.608
(`scratch_geo/live_exact.py`). Slots reading 0.14-0.37 in the same screenshots are either off-deck
cards (`shots/btl40.jpg` holds Arrows / Mini P.E.K.K.A) or empty plates (§5); "no true template" is
the correct reading, not a failure.

**What is left is not geometry.** Split by state, over the 196 video tiles at the fixed crop+pitch:

| state | n | best NCC | margin mean | margin median | frac margin < 0.05 |
|---|---|---|---|---|---|
| lit (sat >= 45) | 61 | 0.551 | **0.278** | 0.363 | 0.07 |
| unaffordable (sat < 45) | 135 | 0.526 | 0.167 | 0.175 | 0.19 |

Lit tiles are essentially solved (7% ambiguous). Unaffordable tiles are 2.4x more ambiguous, and that
is photometry: regressing the greyed asset onto the greyed tile (`scratch_geo/photo.py`) gives gain
0.67-0.74 and relative residual 0.60-0.75, and blurring the asset (sigma 0.8) buys +0.03-0.04 NCC.
The in-hand tile is a **darker, blurrier, lower-contrast** rendering of the same picture, plus fixed
overlays the asset lacks (frame ring, elixir badge + number). Normalisation, not alignment.

## 5. An empty slot is a fifth class

`shots/btl40.jpg` slot 1 and `shots/battle_now.jpg` slot 2 are the "crown" backplate, not cards:

| | gray mean | gray std | sat | Sobel energy | best NCC vs 8 cards |
|---|---|---|---|---|---|
| real card (10 slots) | 63-160 | 54-73 | 87-231 | 52-76 | 0.24-0.72 |
| empty slot (2 slots) | 63-66 | **11-12** | 232-242 | **4-5** | 0.14-0.17 |

A tile is empty iff `mean |Sobel| < 15` — one line, and unambiguous. Without the gate an empty plate
is forced onto some card, and with only 8 templates it usually lands on the same one twice. In the
3 live screenshots I checked, all 3 duplicate hands come from this, not from identity error: the
"4 distinct cards" deck constraint is violated by empty slots *before* any identity mistake happens.

## 6. Can the alignment be recovered without labels?

*Per-frame registration:* nothing to recover. The UI draws the hand at fixed coordinates — top edge
`585 (MAD 0)` at video res, `1112`/`1114` live; frame top line `3.57 +- 1.39` px within the crop
over 196 tiles. A fixed rect, fixed pitch is already exact to a pixel or two.

*Content alignment to the asset:* the shared frame gives the **card box** for free. Averaging the
edge profile over hundreds of tiles (`scratch_geo/frame_stab.py`) recovers top `3.57 +- 1.39` and
bottom `81.3 +- 2.47` (sy to +-1.5%) but left `6.55 +- 4.39` and right `60.3 +- 4.58`, because art
edges compete with the frame horizontally. So the frame recovers `sy` and the translation, but
**not** `sx` — and `sx` is precisely the parameter that varies per card (1.55-1.95). Frame-based
normalisation is an initialiser, not a solution.

What *is* recoverable without labels, and worth testing: with the box + pitch fixed, the 8-card deck
constraint makes the per-card `sx` an EM problem. Given assignments, each card's `sx` is the median
of the fitted scales of its tiles (the §3 table is exactly that computation on a high-margin subset,
and it is reproducible per card); given `sx`, assignments are nearest-template. Seed with the lit,
high-margin tiles and iterate. I did not run this to convergence — it needs the labelled set to score.

## 7. Four labels per card: would that reach 100%?

**Estimator.** For each card c, `theta_c = (sx, sy, tx, ty)` initialised from the frame box
(`1.857, 1.849, 18, 19` tile px for the video rect), refined by maximising
`sum_j NCC(warp(A_c, theta_c), tile_j)` over c's 4 labelled tiles with a 3-stage coordinate search
(0.05 -> 0.01 -> 0.005 in scale, 4 -> 2 -> 1 px in translation). Then:

1. feature = gradient map of the warped, masked art region (mask the frame ring and the elixir badge
   + number, which the asset does not contain);
2. state normalisation = per-(tile, template) least-squares `(gain, offset)` before scoring, which
   absorbs the lit/unaffordable difference measured in §4;
3. score = 8-vector of NCC; decision = Hungarian over 4 slots with the 8-card distinctness
   constraint, after the EMPTY gate (§5);
4. epoch averaging across frames between elixir drops.

**What it needs, and what it cannot fix.**
* 32 labelled tiles, 4 per card, spread over *both* states: lit tiles cannot pin `sx` alone (61 lit vs
  135 grey in my sample).
* 800x1340 captures, not the 420x704 videos: 21,679 px vs 6,020 px per tile, 1.9x linear. At 70x86 the
  unaffordable state already has 19% of tiles under a 0.05 margin before any classifier runs.
* The mask and the gain/offset normalisation — a perfect alignment still leaves ~0.6 relative
  residual (§4).
* 100% looks reachable for lit tiles (0.76 NCC today at *half* the resolution, 7% ambiguous) and
  needs the 4-of-8 Hungarian plus epoch averaging to clean up the unaffordable ones. I would not
  promise it before the 32 labels exist: the honest ceiling I measured at 70x86 is a median margin
  of 0.20, and that is not yet 100% territory.

## 8. Recommended next experiment (in order)

**E1 - re-crop the corpus and re-score (1 hour, highest value).**
`scratch_geo/recrop.py` does the cut. It reads `data/label_seed_A.csv` / `_B.csv`
(`source` = `clip.mp4@Ns`, `slot` 1-4), re-extracts the frame and writes 133x163 tiles, so the 248
tiles need no re-labelling. Verified on both teams:

```
python scratch_geo/recrop.py --csv data/label_seed_A.csv --out data/recrop_A --sheet shots/recrop_A.png
data/label_seed_A.csv: 128 re-cut, 0 no frame, 0 video not found
data/label_seed_B.csv: 120 re-cut, 0 no frame, 0 video not found
```

The frame is confirmed inside the new tile (mean over the 128 A tiles: rows 0-3 dark 45-87, rows 5-8
the bright highlight 202-220, rows 161-162 dark 40-49). **Fix the slot constants first** — video
`LEFT = [101,176,251,326], W = 68, y 583..669`; live `LEFT = [192,334,477,619], W = 133, y 1112..1275`
— then re-run the paired NCC + duplicate-hand test of §4 on `data/recrop_A` / `data/recrop_B`.
*Success:* median per-tile margin > 0.20 and <= 1 duplicate hand in 50 frames.

**E2 - stop reading identity from the 420x704 video.** Capture at 800x1340 (adb screencap) for the
hand and keep the video only for timing. 3.6x the pixels per tile, and the rect is known.

**E3 - state-normalised matching with masks.** Per-(tile, template) `(gain, offset)`, mask the frame
ring and elixir badge, add the `mean|Sobel| < 15` EMPTY gate. This is where the remaining unaffordable
confusion is.

**E4 - per-card `sx` from 4 labels/card (§7), then Hungarian 4-of-8 + epoch averaging.** Only worth
doing after E1-E3, and only scoreable once `rows_A.csv` / `rows_B.csv` are filled.

**Do not** spend more time on keypoint-based alignment at tile resolution (§3).

## Reproduce

```
env -u PYTHONPATH PYTHONPATH=. /opt/anaconda3/bin/python3 scratch_geo/probe10.py          # live card box
env -u PYTHONPATH PYTHONPATH=. /opt/anaconda3/bin/python3 scratch_geo/probe11.py          # video card box
env -u PYTHONPATH PYTHONPATH=. /opt/anaconda3/bin/python3 scratch_geo/fit4.py             # 4-param fits
env -u PYTHONPATH PYTHONPATH=. /opt/anaconda3/bin/python3 scratch_geo/paired.py           # paired crop test
env -u PYTHONPATH PYTHONPATH=. /opt/anaconda3/bin/python3 scratch_geo/read_correct_slots.py  # crop+pitch read
env -u PYTHONPATH PYTHONPATH=. /opt/anaconda3/bin/python3 scratch_geo/live_exact.py       # live 133x163 read
env -u PYTHONPATH PYTHONPATH=. /opt/anaconda3/bin/python3 scratch_geo/state_split.py      # lit vs unaffordable
env -u PYTHONPATH PYTHONPATH=. /opt/anaconda3/bin/python3 scratch_geo/frame_stab.py       # frame stability
env -u PYTHONPATH PYTHONPATH=. /opt/anaconda3/bin/python3 scratch_geo/photo.py            # photometry
```

Figures: `scratch_geo/geometry.png` (current crop vs measured card box), `crop_compare.png`,
`side.png`, `overlay.png`, and the re-cut sheets `shots/recrop_A.png`, `shots/recrop_B.png`.
