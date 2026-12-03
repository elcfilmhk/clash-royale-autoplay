# Placement, learned from 332,607 real plays

Two analyses over the HuggingFace ladder corpus (`il_actions0.parquet`, 5,000 replays). Both mirror the two
sides into one frame (`y' = 31 − y`, `x' = 17 − x`) so they are directly comparable: **y = 0 is our back wall,
y = 16 is the river**. Reproduce with `simlab/placement_stats.py` and the defence block below.

## 1. Where each card belongs

| card | n | median x | median y | IQR |
|---|---|---|---|---|
| Archers | 2,509 | 8 | **7** | 0–11 |
| Musketeer | 2,945 | 9 | **7** | 1–9 |
| Skeletons | 16,210 | 8 | 11 | 8–14 |
| Knight | 10,947 | 8 | 12 | 8–14 |
| Minions | 1,692 | 9 | 13 | 8–14 |
| Giant | 3,163 | 8 | **14** | 9–14 |
| Mini P.E.K.K.A | 4,784 | 8 | **14** | 9–14 |
| Arrows | 5,622 | 9 | **21** | 13–22 |
| Fireball | 6,226 | 9 | **22** | 15–23 |

Troops as a class: median **6 tiles from the river**, 44 % within 4 tiles of it, 30 % deeper than 9. Lanes are
**50/50**.

**The bot used one cell for everything** — `(250, 900)`, which is left lane, mid-depth. That is wrong per card:
humans keep **Musketeer and Archers at the back (y≈7)** and send **Giant and Mini P.E.K.K.A to the river (y≈14)**;
spells are cast **on the enemy side (y≈21–22)**. The bot's role handling was inverted — it pushed its ranged DPS
forward and held its tank back.

**Screen conversion** (800×1340, 41.875 px/tile, our back at the bottom): `y_px = 1340 − y_tiles × 41.875`.

## 2. How humans defend (185,620 responses within 4 s of a threat entering our half)

| measure | value |
|---|---|
| median offset from the threat | **dx 0, dy 0** — same lane, on the threat |
| same lane (|dx| < 3 tiles) | 19 % of all responses (spells skew this) |
| in front of the threat (dy > 0, toward the river) | 45 % |
| behind the threat (dy < 0, toward our tower) | 40 % |

Reading: bodies go **on the threat, in its lane**; the wide spread comes from spells being cast elsewhere.
Our engine's DEFEND branch places at `threat_y + 1.1 tiles` toward our tower, which sits inside that
distribution — so defence placement was never the stupid part. **The cycling cell was.**

## 3. What v7.0 does with this

`Strategy.cycle_y_by_name` carries the per-card medians above, lane chosen from the weakest enemy tower,
alternating when both towers are full. Spells re-enabled so Arrows/Fireball can be cast on a cluster (their
corpus medians put them on the enemy side).

## 4. Still unmeasured on the device

The tablet dropped off ADB before v7.0 could play a match, so every number in this file is corpus-side, not
ladder-side. The claim to test is narrow and falsifiable: **does corpus-fitted placement change the damage-dealt
column?** If yes, the all-or-nothing damage pattern was a placement problem; if no, it is the deck/levels.
