# VLM review of 8 loss clips — 2026-12-10 block

Local model: `OpenUncensored/Qwen4-35B-A3B-Uncensored-GGUF:Q4_K_M` on the Qwen4 hub (`:9010`, vision on).
Input: 6 frames per clip (5 spread across the match + the result screen), 720 px wide, no decision log, no
match context. Clips: full-resolution recordings from `runs/videos/`, 2026-12-10 block (v9.8, 24W–25L).

Prompt asked four things only — DEFENCE placement, ATTACK support, ELIXIR behaviour, most likely cause — and
told the model to answer "cannot tell" rather than invent. Average 12 s per clip.

## What the model reported

| clip | defence | attack | elixir | model's cause |
|---|---|---|---|---|
| 134513 | present | supported | mixed | sustained pushes overwhelmed defence |
| 134941 | **absent** | **alone** | low | units deployed one at a time, easily countered |
| 140047 | **absent** | **alone** | low | could not defend heavy pushes |
| 140419 | present | supported group | mixed | failed to finish tower at 46 HP |
| 140751 | present | supported | **hoarded late** | lost a tower early, converted in double elixir |
| 141929 | **absent** | **alone** | mixed | no supported pushes, units picked off |
| 142631 | **absent** | **no units cross at all** | mixed | failed to deploy at all, lost three towers |
| 143334 | **absent** | **alone** | mixed | attacks lacked support |

**Five of eight independently report the same failure: our attacking cards arrive alone, and our half is empty
when the opponent pushes.** That is a consistent signal from eight separate matches, which is the only reason
it is worth acting on — no single clip proves anything.

## Cross-check against the decision log (the important part)

The model cannot name our cards reliably (it said "Goblin Gang", "Ice Wizard", "Hog Rider"; our deck has no
such cards — those are likely the *opponent's*). So its card identifications are discarded.

Its *placement* claim, however, is independently confirmed by the log of the same 49 matches:

```
median placement y by decision:
  SUPPORT          700   n=333   min 700      <- every single one at exactly y=700
  CYCLE            781   n=248   min 781
  DEFEND           845   n=195   min 780
  LOW-CONF         900   n=189   min 900
  COMBO            509   n=63    min 480
```

- **SUPPORT fires 6.8 times per match and has never once landed anywhere but y=700.** The adaptive branch
  (`y = min(support_join_y, fy + support_gap)`) is unreachable in practice, because it requires a unit across
  the river (y < 520) and our units stop at the bridge (ATTACK-FLOOR targets y=560). So "support" is a fixed
  spot 90–200 px behind whatever it is supposed to be helping — the card arrives late and alone, exactly as
  the model described.
- **COMBO (63 fires, median y=509) is the only rule that actually joins a push.** It is 10× rarer than
  SUPPORT, which means the bot mostly performs the broken version of the same idea.

So the model's qualitative read and the log's quantitative read agree on the same defect. That is the basis
for the suggestions below.

## Three candidate changes

**A. SUPPORT follows the leader instead of a fixed y=700** (highest confidence)
Require the lead unit to be within 120 px of the river (y < 640) before calling the play SUPPORT, then place at
`min(760, fy + 90)` so the card lands behind *that unit* rather than at a constant. Removes the fixed-coordinate
branch that produces 333 identical placements per block.
Risk: fewer SUPPORT fires (some become DEFEND or CYCLE) — measurable as a drop in the SUPPORT share.
Measurement: `median |y_support - y_lead|` should fall from ~140 to <100; grouped deploys (2+ cards within 3 s)
should rise from the current near-zero.

**B. CYCLE at the bridge, not the back** (medium confidence)
248 cycle deploys land at y=781, which neither defends nor pressures. Cycling at y≈600 sends a cheap card at
the bridge where it at least forces a response.
Risk: more elixir spent on meaningless pushes, which is the mistake v9.7 made.
Measurement: elixir spent/generated stays ≤115%, and losses per block do not rise.

**C. A defence reserve** (lower confidence, addresses the elixir finding)
The model reads the bar as chronically low/mixed; the log says we spend 112–125% of generated elixir. Hold
CYCLE below 5 elixir so a defence is affordable.
Risk: holding has produced 40-second idles before. Needs a watchdog on idle time.

## What I did not do

No strategy change was shipped from this review. A is the only one with both a mechanism and a measurement
that can falsify it, and it deserves its own block rather than being bundled with B or C.
