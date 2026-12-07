# Block 53 - v9.4 thirty-match review and A/B design

Date: 2026-12-08  
Strategy: `v9.4.0`  
Deck: spear-giant / live current-ladder level mix  
Evidence: `runs/results.jsonl` rows 780-809, raw transcript `runs/block30-v94-20261208.log`

## Result

**30 matches: 18W-12L (60.0%).** Wilson 95% interval: **42.3-75.4%**. The interval includes 50%, so this block
does not prove the deck is better than break-even.

| metric | wins (n=18) | losses (n=12) | all (n=30) |
|---|---:|---:|---:|
| confirmed deploys / match | 24.6 | 21.8 | **23.5** |
| deploy attempts / match | 30.6 | 26.2 | **28.8** |
| defends / match | 4.8 | 4.9 | **4.9** |
| duration / match | 169.1 s | 152.1 s | **162.3 s** |

Confirmed deploy rate was **81.4%** (704 / 865 attempts). Three losses ended under 100 seconds; one win ended in
47 seconds. Remove the four short games and the deployment and defend averages move materially, so the raw
per-match split is not a clean causal comparison.

## Elixir

The match transcripts report:

- generated: **2,158** total, **71.9 / match**
- spent: **2,643** total, **88.1 / match**
- reported spent / generated: **122.5%**
- leaked at cap: **30** total, **1.0 / match (1.4% of generated)**

Spent cannot physically exceed generated elixir by 22.5%. The accounting includes carried-in elixir and an
estimated gauge error, so treat these as telemetry, not a conservation law. They are still useful for comparing
relative behaviour. Winning matches spent 123.3% of reported generation and losses 121.1%; the difference is not
meaningful.

## Spells

Fireball was attempted **49 times across 22 / 30 matches**, mean pre-cast elixir **5.33**.

| cast path | casts | share |
|---|---:|---:|
| generic low-confidence cycle | 40 | 81.6% |
| low-confidence defence | 8 | 16.3% |
| explicit targeted spell | 1 | 2.0% |

Target placement is the stronger finding:

| target band | casts |
|---|---:|
| own half, `y >= 900` | **45** |
| bridge/defence band, `700 <= y < 900` | 3 |
| enemy half, `y < 700` | 1 |

Twenty casts used each of the repeated safe-cycle points `(330,900)` and `(470,900)`. Nominal Fireball spending
was 196 elixir, or 6.5 / match, though at least one attempt failed without spending. The bot is not using
Fireball as a spell most of the time; it is cycling it as a generic slot.

## Loss pattern

The persisted data does **not contain per-match tower HP at the end**. Result screenshots record crown-state
pixels, not remaining tower health, and the block did not dump battle-state snapshots. Any claim about exact
end-of-match tower HP would be fabricated.

The crown proxy is available:

- 6 / 12 losses ended with zero crowns for us; the other 6 ended with one.
- 7 / 12 losses conceded three crowns; 3 conceded two; 2 conceded one.
- Every win took at least one crown; 15 / 18 wins also conceded at least one.

The result is all-or-nothing at the crown level, but not because wins defend more: **4.8 defends/match when
winning vs 4.9 when losing** is indistinguishable in this sample.

## Biggest lever

The single biggest observable leak is **low-confidence CYCLE selecting Fireball**. It accounts for 40 of 49
spell attempts, and 45 of 49 Fireballs were aimed on our own half.

The direct waste is well supported. The claim that fixing it will add wins is **not established by this
observational block**. A controlled post-fix block is required.

## A/B comparison plan

No live A/B series was run because the only owned B candidate, spawner-siege, still contains Goblin Hut at
level 3. That is too far below the A deck to call the comparison fair.

Once Goblin Hut reaches level 5:

- A: spear-giant.
- B: Goblin Hut · Giant · Knight · Musketeer · Mini P.E.K.K.A · Archers · Minions · Fireball.
- Alternate in ABBA blocks, not eight consecutive matches on one deck. This balances session drift and opponent
  changes. Start with **8 A + 8 B** as a pilot.
- For a preference decision, continue to **30 matches per deck**. The 8-match pilot is descriptive only.
- Record win/loss, opponent trophies, our trophies, deploy confirmations/attempts, defends, reported elixir
  generated/spent, Fireball casts by target band, crown result, and duration.
- Prefer B only if the 95% interval for the A/B win-rate difference excludes zero, the estimated edge is at least
  10 percentage points, and deployment/defence/elixir guardrails do not regress. Otherwise keep A.
