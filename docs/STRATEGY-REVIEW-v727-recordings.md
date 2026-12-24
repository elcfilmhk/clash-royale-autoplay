# Recordings Follow-up: v7.27

Date: 2026-12-24

Branch: `review/v727-live-snapshot`

This follow-up independently checked the clip-level claims in the v7.27 strategy review using
the read-only recordings at
`/Users/jerryho/.hermes/cache/scratch/cra/runs/videos`. No recording, log, live tree, strategy
entry, or device was modified.

## Verdict Summary

| Claim | Verdict | Independent result |
|---|---|---|
| `064853` has a false enemy bar near `(667-677, 693)` at clip t=2 | **Corrected** | No such bar is returned by `Senses._bars` at t=2 or anywhere in the first 10 seconds at 30 fps. A recurring red bar at `(679,692,w=18,h=4)` appears at t=40-42, followed by `(676,692,w=24,h=4)` at t=44-49 and 63.5-69.5. |
| Bars near `(762,1053)/(764,1061)` appear in every frame of `064233` and `063145` | **Corrected** | They recur in many frames but not every frame, with varying coordinates and dimensions. Their y values are at or below 1040, outside `UNIT_Y1=1030`, so `Senses.read` filters them out before they can become threats. |
| The bot chose right-lane defenders at t=2/5.8/8.8 while the left tower fell | **Confirmed** | All three logged threat x-values are right-lane. The left blue tower bar becomes persistently dark at t=15.5; the right bar stays 82-84 px through t=119. An independent red-motion pixel proxy is 3.9x larger in the left lane than the right over 0-10 seconds. |
| A real left-lane unit bar at `(175,732,w=18,h=3)` exists at t=6 and is dropped by `h <= 3` | **Not reproducible** | The exact bar is absent at t=6, in every 30 fps frame from 4-8 seconds, and in the full clip at 5 fps. The `h <= 3` code defect exists, but this clip does not contain the claimed dropped bar. |
| 24-clip wrong-lane sample: first DEFEND 8/24; pre-loss window 6/16 | **Corrected** | Wider audit resolves 116/118 loss clips: first DEFEND lane agrees in 62/116 (53.4%). In the 20 seconds before the logged `LOST`, modal DEFEND lane agrees in 45/94 (47.9%). Anchoring the same window to the pixel-confirmed tower disappearance gives 36/97 (37.1%). |

## Method

### Clip map and population

The seven v7.27 logs contain 118 result-bearing losses. Every loss has at least one referenced
recording, and all 137 referenced `_1`/`_2` files exist. Of the 118 losses:

- 117 logs contain a `LOST a tower` line.
- One loss has no `LOST` line and is a 9.4-second stale-result retry: its `_1` clip begins with
  both tower bars already absent. It was excluded from tower-loss statistics.
- One loss logs `LOST` at 117.9 seconds but its recording shows no persistent tower-bar
  disappearance before the bot's 200-second cap. It was not assigned a lane.

Thus 116 losses have a pixel-resolved first fallen tower and a corresponding logged loss time.

### Named bars

Full-resolution frames were decoded directly from the 800x1340 recording with `ffmpeg`. RGB frames
were passed to this repository's `autoplay.senses.Senses._bars(frame)`. Selected clips were scanned
sequentially at 30 fps where frame-level timing mattered and at 0.5-second intervals over full
clips where persistence mattered. No vision model was used.

For persistence counters, `Senses._bars` was called at 2 samples/second:

- `064233_1.mp4`: 297 samples.
- `063145_1.mp4`: 360 samples.
- `063145_2.mp4`: 44 samples.

### Tower-bar series

The tower anchors were checked against intact and damaged frames:

- Our princess tower HP bars occupy y=826-850.
- Full widths are 83-84 px.
- Left and right anchors are x=174 and x=569.
- The blue rule is `B > 120 and B - R > 55 and B - G > 20`.
- A column contributes when at least three blue pixels appear in the band. Contiguous columns,
  with gaps up to four pixels bridged, give the measured bar width.

Both `_1` and `_2` segments were processed in logging order. The final two seconds of the final
segment were trimmed because `screenrecord` stops after the result overlay begins.

To avoid calling an occlusion a destroyed tower, dark means width `<=10 px`, and a tower was
dated only when:

1. Dark width persisted for at least 3.0 seconds (six half-second samples).
2. At least 80% of all later samples in the clip remained dark.
3. There was no bright recovery lasting 2.0 seconds or more.

The first sample satisfying those conditions is the pixel-dated tower disappearance. This rejects
short occlusions such as the right tower in `064853`, which momentarily reads 0 at t=9 and 15.5
before returning to 82-84 px.

### Wrong-lane comparison

For every resolved clip:

- `L` is threat x `<400`; `R` is threat x `>=400`.
- The first DEFEND lane is the lane of the first logged `DEFEND` line in the match.
- The pre-loss window is `[logged_LOST - 20 s, logged_LOST]`.
- A match's window lane is its modal DEFEND lane. Ties are reported separately.
- Decision-level agreement is the fraction of individual DEFEND lines in those windows whose
  lane equals the fallen lane.

As a sensitivity check, the same window was also anchored to the pixel-dated disappearance rather
than the bot's logged `LOST` time.

## Claim 1: Phantom Bar and Static Components

### `064853_1.mp4`

At exact clip time 2.0 seconds, `Senses._bars` returns no enemy component near
`x=650-690, y=680-705`, and sequential scanning at 30 fps finds none throughout 0-10 seconds. The
logged `DEFEND x=677` at match time 2.0 therefore cannot be attributed to the previously reported
bar in the recording at t=2.

A similar scenery-like red component does exist later:

| Clip time | Component returned by `Senses._bars` |
|---:|---|
| 40.0-42.0 s | `{'side':'enemy','x':679,'y':692,'w':18,'h':4}` |
| 44.0-49.5 s | `{'side':'enemy','x':676,'y':692,'w':24,'h':4}` |
| 63.5-69.5 s | `{'side':'enemy','x':676,'y':692,'w':24,'h':4}` |

The component is a fixed horizontal red rectangle with no moving unit outline in the right
lane. The log records `DEFEND x=675` at match t=64.9, which aligns with the 63.5-69.5 appearance.
The other logged x=677 decisions at t=2.0 and t=109.0 do not align with this same component.

The conclusion that this is an actionable phantom is therefore **partial**: the recurring y~692
artifact is real and aligns with at least one logged defence, but the supposed t=2 example and
the attribution of every x=677 line to this one artifact are not confirmed.

### King-tower-area components in `064233` and `063145`

`Senses._bars` returned an enemy component near the reported box in:

- `064233_1.mp4`: 91/297 half-second samples, 30.6%.
- `063145_1.mp4`: 148/360 samples, 41.1%.
- `063145_2.mp4`: 3/44 samples, 6.8%.

The common rectangles vary among nearby signatures such as
`(764,1056,w=40,h=16)`, `(767,1053,w=30,h=10)`, `(763,1053,w=38,h=10)`, and
`(764,1054,w=28,h=4)`. They are not a single identical bar present in every frame.

More importantly, the reported y coordinate is 1053-1061. `Senses.read` applies
`UNIT_Y0 <= y <= UNIT_Y1` after raw classification, with `UNIT_Y1=1030`. These bars are removed
before `enemy_units` and `threats` are returned. They cannot cause DEFEND or fail the PUSH
threat-count gate in the engine reviewed here.

## Claim 2: Right-Lane Defenders, Left Tower Lost

The `064853` match is run4 match28. Its first three DEFEND decisions are:

| Time | Logged threat | Target | Lane |
|---:|---:|---:|---|
| 2.0 s | `x=677 w=18` | `(525,881)` | R |
| 5.8 s | `x=548 w=50 tank` | `(525,705)` | R |
| 8.8 s | `x=520 w=18` | `(520,934)` | R |

All three are right-lane choices. The independent blue-bar series is:

| Clip time | Left width | Right width |
|---:|---:|---:|
| 0 s | 83 | 84 |
| 2 s | 84 | 84 |
| 4 s | 42 | 84 |
| 6 s | 70 | 84 |
| 8 s | 53 | 84 |
| 9 s | 36 | 0 (brief occlusion; returns) |
| 14 s | 42 | 84 |
| 15.5 s | 0 | 84 |
| 16 s | 0 | 82 |
| 60 s | 0 | 84 |
| 119 s | 0 | 84 |

The intermediate left widths fluctuate because blue units and effects occlude the bar. The
sustained event is unambiguous: the left tower first becomes persistently dark at 15.5 seconds,
while the right tower remains at 82-84 px. The logged `LOST` is at 14.5 seconds, 1.0 second
earlier.

As a separate motion check, 10 fps frames over 0-10 seconds were differenced against the
preceding frame. In the y=520-820 arena band, changed pixels that were also in the red mask
totaled 116,797 in the left lane versus 29,971 in the right lane, a 3.9x left-lane predominance.
This supports the left-side engagement without assigning card identities.

Verdict: **confirmed** for the right-lane decisions and left first tower loss. The statement
"only visible enemy push" is stronger than the raw pixel detector can prove by itself, since its
red mask contains many static scenery components; the tower series independently establishes
that only the left tower took fatal damage.

## Claim 3: Missed Left-Lane `h=3` Unit Bar

The originally claimed bar was `(x=175, y=732, w=18, h=3)` at clip t=6.

Independent checks:

- Exact t=6.0: no component at `x=155-195, y=710-750`.
- Every 30 fps frame from 4.0-8.0 seconds: no `(175,732,w=18,h=3)` or nearby `h <= 3` bar in
  `x=165-185, y=722-742`.
- Full `064853_1.mp4` sampled at 5 fps over all 125 seconds: no exact `h=3, w=18` bar around
  `x=175, y=732`.
- At t=5.8, `Senses._bars` does return an `h=3` component `(527,651,w=18,h=3)`, but it is in
  the right lane and is not the claimed left-lane bar.
- The nearest early left-lane component occurs around t=6.2 at `(194,720,w=19,h=7)`.

Verdict: **not reproducible** for this clip and timestamp. The engine rule at
`autoplay/senses.py:204-205` really does send all `h <= 3` bars to `towers`, so the defect is real
in code. This recording does not show the claimed real h=3 left unit bar being lost, and it
should no longer be cited as proof of that failure mode.

## Claim 4: Wider Tower-Lane Audit

### Coverage and first fallen lane

Of 118 v7.27 loss recordings:

- 116 have a pixel-dated first tower disappearance: 80 left (69.0%) and 36 right (31.0%).
- One (`run1` match17, `011941_1.mp4` + `011941_2.mp4`) has no sustained disappearance before
  the recording ends at the bot's 200-second cap; the logged `LOST` at 117.9 seconds is not
  supported by the pixel bars.
- One (`run3` match23, `045711_1.mp4`) is the excluded 9.4-second stale-result retry.

The pixel-dated disappearance minus logged `LOST` time has median -2.5 seconds, mean +9.1
seconds, and range -9.2 to +98.6 seconds:

- 74 recordings lose the bar 0.5-9.2 seconds before the bot confirms `LOST`.
- 42 recordings lose it later: 6 within 3 seconds, 8 another 3-20 seconds later, and 28 more than
  20 seconds later.

This means the bot's logged `LOST` time is a debounced detection, usually slightly late
(consistent with `TowerTimeline.DEBOUNCE=5`), but in 28 cases an earlier transient occlusion was
logged as a loss tens of seconds before the real tower fell. That is why the log-anchored and
pixel-anchored rates below differ.

### First DEFEND

| Definition | Match | Rate |
|---|---:|---:|
| First logged DEFEND lane equals first tower fallen | 62/116 | 53.4% |
| Majority of first five logged DEFEND lanes equals first tower fallen | 52/116 | 44.8% |
| Mean numeric x of first five DEFENDs, reproducing `wrong_lane.py`'s rule | 44/116 | 37.9% |

The prior report described 8/24 as "first DEFEND lane," but its script actually takes the mean
numeric x of the first five DEFEND lines. On the last 24 resolved losses, that script-style rule
agrees in 10/24 (41.7%), while the literal first DEFEND agrees in 12/24 (50.0%).

### Before logged `LOST`

Among the 116 resolved losses, 94 have at least one logged DEFEND in
`[logged_LOST - 20 s, logged_LOST]`.

| Metric | Result | Rate |
|---|---:|---:|
| Modal DEFEND lane equals fallen lane | 45/94 | 47.9% |
| Modal DEFEND lane excluding 8 ties | 45/86 | 52.3% |
| First DEFEND in window equals fallen lane | 48/94 | 51.1% |
| Last DEFEND in window equals fallen lane | 53/94 | 56.4% |
| At least one DEFEND in window on fallen lane | 59/94 | 62.8% |
| Individual DEFEND decisions on fallen lane | 85/192 | 44.3% |

Excluding logged threat x=670-682 from the same decisions:

- Modal lane: 45/87, 51.7%.
- Decision-level: 79/159, 49.7%.

Restricting to clips whose pixel disappearance is within 12 seconds of the logged `LOST`:

- 73 matches have a window: modal 32/73, 43.8%; decision-level 66/159, 41.5%.

### Before pixel-dated tower loss

The logged time is unreliable in 28 clips, so the same 20-second analysis was repeated using the
first sustained bar disappearance:

- 97/116 matches have at least one DEFEND in `[pixel_dark - 20 s, pixel_dark]`.
- Modal lane agrees in 36/97, 37.1%.
- Individual decisions agree in 74/201, 36.8%.
- First DEFEND in window agrees in 40/97; last in 45/97.

That 37.1% is close to the earlier report's 6/16 (37.5%), although the original denominator and
anchor are not exactly reproducible. Using the actual pixel tower loss is the causally relevant
comparison: the bot chose the fallen lane as a modal choice in only about 37% of losses that had
a defence decision in the final 20 seconds.

## Correction to the Strategy Review's Sensing Section

The earlier review correctly stated that the named frame claims were not recheckable from the
repository snapshot alone. With the external recordings now available, the following corrections
apply:

1. The `064853` t=2 phantom-bar example is wrong. A similar right-lane artifact exists later at
   t=40-49 and 63.5-69.5, and aligns with the logged x=675 decision at t=64.9.
2. The reported king-tower-area bars are recurring, not present in every frame, and are filtered
   out because y is outside the unit band. They are not threat/gate inputs.
3. The specific `(175,732,w=18,h=3)` claim is absent from `064853`. The `h <= 3` code risk
   remains, but this clip does not prove a real h=3 unit was dropped.
4. Wrong-lane defense is still observable, but its wider rate is not 33% for first choice. On
   the 116 resolved losses it is 53.4% for the literal first DEFEND and 47.9% modal agreement
   before the logged loss. It is 37.1% when aligned to the actual pixel tower loss, the more
   relevant endpoint for evaluating defence.

These corrections weaken the evidence for hard-coding a broad suppression rule. They do not
remove the need to validate any sensing change on labelled frames before a ladder arm:

- raw red components still produce many false lanes and a recurring y~692 artifact;
- ordinary `h <= 3` and `still_there` demotion remain risky in code;
- the pixel tower-loss anchor confirms that final-window defence choices are wrong-lane far
  more often than not.
