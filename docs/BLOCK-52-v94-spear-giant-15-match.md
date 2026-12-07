# Block 52 - v9.4 spear-giant 15-match validation

Date: 2026-12-07  
Device: Samsung SM-X115 `R83W90N98RB`  
Strategy: `v9.4.0` (low-confidence slot cycle)  
Deck selector: `spear-giant`  
Capture: `CRA_DUMP=1 CRA_ONNX_UNITS=1`  
Command base: `--matches 15 --max-matches 15 --max-seconds 200 --attended`

## Result

**15 matches: 8W-7L (53.3%).**

| metric | v9.3 baseline | v9.4 | change |
|---|---:|---:|---:|
| record | 4W-6L | **8W-7L** | +4 wins |
| confirmed deploys / match | 22.7 | **28.7** | +6.0 (+26.3%) |
| deploy attempts / match | 57.2 | **33.9** | -23.3 (-40.7%) |
| attempts confirmed | 39.7% | **84.5%** | +44.8 pp |
| failed attempts / match | 34.5 | **5.3** | -29.2 (-84.6%) |
| defends / match | 9.8 | **5.0** | -4.8 |

The final block contains **430 confirmed deploys from 509 attempts**. Average duration was **175.6 s**.
The win-rate change is a small-sample observation, not evidence that the strategy itself is promoted; the
measured operational change is deploy reliability.

## Match records

| # | result | confirmed | attempts | defends | duration |
|---:|---|---:|---:|---:|---:|
| 1 | win | 25 | 31 | 7 | 172.7 s |
| 2 | loss | 10 | 11 | 0 | 77.4 s |
| 3 | loss | 22 | 31 | 7 | 174.4 s |
| 4 | win | 24 | 31 | 5 | 174.1 s |
| 5 | win | 32 | 39 | 5 | 201.4 s |
| 6 | win | 21 | 27 | 5 | 163.0 s |
| 7 | loss | 34 | 37 | 4 | 200.5 s |
| 8 | loss | 65 | 73 | 15 | 200.4 s |
| 9 | loss | 26 | 30 | 2 | 174.9 s |
| 10 | loss | 33 | 39 | 9 | 203.3 s |
| 11 | win | 26 | 29 | 4 | 174.5 s |
| 12 | win | 24 | 32 | 3 | 173.9 s |
| 13 | loss | 26 | 26 | 3 | 152.7 s |
| 14 | win | 29 | 34 | 4 | 188.5 s |
| 15 | win | 33 | 39 | 2 | 202.1 s |

One additional battle ended without a readable result and was retried rather than counted. The final
single-match command supplied the 15th recorded row after the series command exhausted its attempt budget.

## Failure diagnosis

The v9.3 block made 345 failed attempts, or 34.5 per match. The frame audit found the hand decoder's best and
second-best assignments were within 0.15 on **1,777 / 1,949 decision frames (91.2%)**; all four playable slots
were ambiguous on **779 / 1,949 frames (40.0%)**. Name-dependent rules were therefore acting on an unreliable
identity most of the time.

| mode | v9.3 | v9.4 final block |
|---|---:|---:|
| final unconfirmed attempts | 345 (34.5/match) | **79 (5.3/match)** |
| pre-gesture rejection / unclassified | ~308 (30.8/match) | **13 (0.87/match)** |
| no-spend gesture, followed by x +/- 18 retry | 29 (2.9/match) | 105 (7.0/match) |
| `still in hand after retry - giving up` | 9 (0.9/match) | **4 (0.27/match)** |
| final unaffordable verdict | 28 (2.8/match) | **0** |
| unreadable deploy verdict | not isolated | 1 (0.07/match) |

The final pre-gesture rejections were four `slot_rest`, four `slot_floor`, and five
`affordability_margin`. `card_rest`, `learned_floor`, and `selection_failed` were all zero. In v9.4,
**2,008 decision frames (133.9/match) used the low-confidence route**.

No-spend is now the dominant remaining actuation signal, but it is not equal to a failed deploy:
many retries confirm on the second tap. Every no-spend event retried at the adjacent x coordinate, so coordinate
drift is the retry response rather than a separate root cause. A tap landing on a different card is not directly
identifiable from the persisted result ledger; it remains part of the residual unconfirmed attempts and needs a
frame-level tap audit before claiming a count.

## Cause and fix

The first instrumented v9.4 match isolated the dominant silent rejection: 31 of 61 attempts were blocked by
`learned_floor`. That floor had been learned under the guessed card name. Because low-confidence identity is
unreliable, one bad name could block every slot holding the real card and collapse throughput.

The fix has two parts:

- `v9.4.0` bypasses name-dependent SUPPORT/PUSH/CYCLE when the hand gap is below 0.15 or every slot is
  ambiguous, rotates ready affordable slots, and still defends by placing a ready slot between the threat and
  tower.
- Learned low-confidence rests and elixir floors are keyed by **slot**, while confident reads remain keyed by
  card name. Blocked slots are fed back to the strategy so it can select another ready slot.

## Regression coverage

`tests/test_low_confidence_cycle.py` asserts that v9.4 is registered, v9.3 preserves identity policy, low-gap
states emit `LOW-CONF CYCLE`/`DEFEND LOW-CONF`, slots rotate, and learned-blocked slots are skipped.
`tests/test_deploy_metrics.py` covers slot-keyed floor learning and confirmed-versus-attempt accounting.

Verification gates:

```text
env -u PYTHONPATH /opt/anaconda3/bin/python3 -m pytest tests -q
env -u PYTHONPATH /opt/anaconda3/bin/python3 tools/test_cell_planner.py
```

## Remaining work

1. Instrument the tap itself to distinguish a missed selection tap from a placement tap after a valid card
   selection. The 79 residual unconfirmed attempts are the next measurable target.
2. Add a frame-level audit for the card under the finger immediately before release. The ledger can prove a
   deploy did not spend, but it cannot prove which card the game selected.
3. Do not tune win rate from this 15-match block alone. Keep deployment reliability as the promotion gate until
   the residual no-spend rate is lower and independently attributable.
