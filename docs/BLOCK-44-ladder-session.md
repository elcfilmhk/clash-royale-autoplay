# Block 44 — five-win attempt, 2026-12-06

## Result

**5 consecutive wins: not achieved. Best streak 4.** 45 ladder matches, **19W–26L (42.2 %)**.

| series | strategy | W–L | best streak |
|---|---|---|---|
| ladder1 | v7.23 play-from-three | 2–3 | 1 |
| ladder2 | v7.24 no-mono-cycle | **7–7** | **4** |
| ladder3 | v7.25 one-card-per-tick | 4–5 | 3 |
| ladder4 | v7.24 + Archers/Minions/Spear Goblins upgraded | 2–6 | 1 |
| ladder5 | v7.24 + all placement/elixir fixes | 4–5 | 1 |

The earlier all-time rate was 34 % (n=138); this block is 42 %, but the sample is small and the best streak did not
improve on the existing best of 4. **Do not read 42 % as an improvement yet** — n=45 with five changing variables.

## Defects found and fixed (all measured, all committed)

1. **Elixir gate never closed.** `cycle_at 3.0` halved by a doubled bar = 1.5, under the 3-cost card in hand.
   45 deploys in one loss, `spent 16 vs generated 8 (192 %)`. Floored at cost+0.5 → 101–110 % afterwards.
2. **Mono-repeat across rules.** hand_conf 0.0–0.28 means a spent slot still reads as "in hand", so CYCLE,
   SUPPORT and COMBO all replayed the same card (6× Minions in 10 s). 2.5 s cycle gap + global 2 s same-card gate.
3. **Support placed in the map corner.** `clear_of_towers(640)` → 705, past the 620 tower. Musketeer/Archers/
   Minions/Mini P.E.K.K.A landed at x=695–724 and walked the whole arena alone. Now prefers the legal side nearer
   the lane centre (640 → 525). Corner deploys in the last series: **0**.

## The diagnosis that matters

**The bot plays 11.6–17.2 deploys/min. A human plays ~5.** Every card is spent the moment it is affordable, so
elixir never accumulates into a push that survives a defence. Wins come from 30–45 deploys of chip damage; losses
come from 40–50 deploys that feed the opponent's counterpush.

That is a *policy* problem, not a parameter problem: no amount of cycle_at tuning fixes a bot that refuses to hold.
The next change must be a hard **deploy rate budget** (cap at ~6/min, bank the rest) plus a rule that a push requires
tank + support together — not another threshold tweak.

## Upgrades applied this block

Archers 4→5 (150 g) · Minions 5→6 (4,000 g) · Spear Goblins 4→5 (1,500 g). Account level 63→66, gold 81,625.
Confirmed on each card's own stat panel (HP/damage deltas), not by trusting the button.
