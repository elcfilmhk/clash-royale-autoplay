# Next moves — 2026-12-11, after block 59

Written at 14:30 while block 59 was still running (37/50, 19W-18L). This supersedes the hypothesis list in
`NEXT-STEPS.md` for the current phase; that file stays as the historical spec.

## Where six arms have got us

| arm | result | verdict |
|---|---|---|
| v9.5 SUPPORT off | 3W-7L | refuted |
| v9.7 loose ambiguity | 42%, -110 trophies | refuted |
| v9.8 deploy target y=950 → bridge | real fix, insufficient | kept |
| v9.9 no opener all-in | gate works, rate flat | kept |
| v9.10 SUPPORT follows the lead | 40% (n=45) | neutral |
| v9.11 cycle at bridge + reserve | 49%, 848 → 695 | neutral |
| v9.12 intercept in front | ~50% at 37 matches; DEFEND y 845 → 724 | mechanism works, rate flat |

**Rule changes have stopped moving the number.** Elixir is ruled out twice (median 5.26 elixir at a decision, 0%
of decisions under 3, identical quartiles in wins and losses). Placement is now confirmed to execute — the median
DEFEND y really did move from 845 to 724 — and the win rate still did not move. Card levels are blocked by copies,
not by gold.

Two things remain that are measurable and have never been tested.

## 1. Is the bot blind? (highest value, cheapest test)

Every loss review this week hit the same wall: *the defence was never placed where the push was*. Every explanation
tried so far concerned the rule that chose the card. None concerned whether the bot could SEE the push.

Evidence that it often cannot:

- `[opp] units=0` in **100% of frames of 100% of matches** — though that line is the opponent MODEL, a different
  subsystem from the detector, which is exactly why this has been impossible to settle.
- Threats only count above `OUR_HALF_Y = 700` — a third of the way to the tower.
- In the reviewed 072609 loss the tank was **lost by the tracker** between t=9.7 s and t=14.1 s (the reviewer
  corrected an earlier "rules" claim to a detection gap).
- The VLM reported "no player units near the enemy push" in 10 of 10 loss clips.

**Instrumentation added in this commit:** `[sense] frames=N enemy=X threats=Y ours=Z towers ours=A theirs=B`,
printed every 30 frames (≈20 s). It reports the DETECTOR's view, which has never been logged.

**Test:** one 10-match block, then compare `enemy` (units seen anywhere) with `threats` (units past y=700).

- `enemy` near 0 while the recordings show multi-unit pushes → detection is the bottleneck and every defence rule
  so far has been decorating a blind system.
- `enemy` healthy but `threats` small → the y=700 gate is the problem; lowering it is one variable with a clear
  prediction (defends rise, push frequency falls).

**Falsifier:** `enemy` averaging under 1 across a whole block while replays show pushes.

## 2. The deck we cannot grow, vs the deck we can

The spear-giant ladder deck is frozen: every slot is copy-blocked (Knight 81/100, Archers 48/800, Minions 69/100,
Spear Goblins 178/200, Fireball 2/10, Giant 2/20, Mini P.E.K.K.A 4/20, Musketeer 3/20).

The B-team deck (`battle-ram-bridge`) is upgradeable **today**, with gold already in hand:

| card | level | copies | cost to next |
|---|---|---|---|
| Cannon | 6 → 7 | 114/100 | ~1,000 |
| Battle Ram | 6 → 7 | 26/20 | ~4,000 |
| Arrows | 2 → 3 | 16/4 | ~50 |
| Goblin Hut | 3 → 4 | 65/2 | ~200 |

≈5,500 gold takes that deck's average level from 6.6 to **7.4**, against a deck that cannot improve at all. Deck
strength is the only lever with a mechanism behind it anywhere in this project.

**Plan:** answer the detection question first, then run 50 matches on `battle-ram-bridge` at the upgraded levels,
same strategy version, and compare with the spear-giant baseline (46-51%).

## 3. Small but known

- **Failed taps: 0.8/match** (30 in 37) even after the retry fix. A per-slot histogram would say whether it is
  geometry or bad luck.
- **Log rotation.** Each block truncates `~/.hermes/cra/daily/<date>.out`, so a second block on the same day
  destroys the first's raw rows. Archive to `<date>.<HHMM>.out` before truncating. Not applied yet because the
  script was running and editing a live shell script has corrupted a run before.

## Order

1. 10 matches with the `[sense]` line, plus `CRA_ONNX_UNITS=1` (that detector already exists and is opt-in),
   compared against a bar-only run. **Detection is the question; everything else waits on it.**
2. One variable from the answer: lower the y=700 gate, or wire the ONNX units in.
3. Then the deck: upgrade battle-ram-bridge, run 50.
4. Housekeeping between blocks: log rotation, per-slot tap histogram.
