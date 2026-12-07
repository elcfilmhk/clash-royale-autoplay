# Block 51 — deploy failure diagnosis

## Baseline

The v9.3 ten-match block recorded:

- **227 confirmed deploys / 572 decision attempts**
- **345 failed attempts**, or **34.5 per match**
- **60.3% of attempts did not produce a confirmed card**

The result ledger and the persisted Codex terminal output were joined to recover the per-match failure counters.

## Failure modes

| mode | events | per match |
|---|---:|---:|
| hand assignment gap < 0.15 | 1,777 / 1,949 frames (91.2%) | context for most decisions |
| all four playable slots ambiguous | 779 / 1,949 frames (40.0%) | context |
| `no spend` retry | 29 | 2.9 |
| `still in hand after retry - giving up` | 9 | 0.9 |
| final unaffordable verdict | 28 | 2.8 |
| pre-gesture rejection / unclassified | ~308 from result ledger | ~30.8 |

Every logged `no spend` retried at `x ± 18`. Coordinate drift is therefore real, but it is the retry response,
not a separate cause. The dominant loss is not coordinate drift: it is decisions selecting a name/identity that
the runner then rejects before a gesture, or that do not consume the card after selection.

The frame audit over all 11 recorded directories used 1,949 decision frames. Only 172 frames had a hand gap at or
above 0.15. The reader almost never supports the identity-based SUPPORT/DEFEND/CYCLE policy it feeds.

## Fix

`v9.4.0` introduces `low_confidence_cycle=True`:

- below a 0.15 hand gap, or when every playable slot is ambiguous, name-dependent modes are bypassed;
- a threat still receives a ready affordable slot placed between the threat and tower;
- otherwise the bot rotates across affordable ready slots with fixed safe targets;
- the full v9.3 policy remains active when the hand assignment is committed.

The runner now also carries `hand_gap` into the decision state and reports pre-gesture rejection causes:
`card_rest`, `learned_floor`, `affordability_margin`, and `selection_failed`.

The first instrumented live validation exposed the dominant silent mode directly: one v9.4 match made 61
attempts with only 20 confirmations, and **31 attempts were rejected by `learned_floor`**. The learned floor was
stored under the guessed card name, so the same wrong label could block every slot containing the real card.

The final fix keys low-confidence floors/rests by **hand slot**, exposes blocked slots to the strategy, and uses
a conservative pending verification cost. Confident reads keep the existing per-card learning.

## Regression test

`tests/test_low_confidence_cycle.py` fails against the v9.3 behavior because v9.3 cannot emit
`LOW-CONF CYCLE`/`DEFEND LOW-CONF`. The same states pass with v9.4, including slot rotation and low-confidence
defence.

## Live validation

The final 15-match v9.4 block measured **430 confirmed deploys from 509 attempts**: 28.7 confirmed and 33.9
attempts per match, versus v9.3's 22.7 from 57.2. Failed attempts fell from 34.5 to 5.3 per match, and
`learned_floor` was zero after the slot-keyed fix. Full evidence:
`docs/BLOCK-52-v94-spear-giant-15-match.md`.
