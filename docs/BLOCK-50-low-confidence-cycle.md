# Block 50 — low-confidence hand fallback

## Defect

The ten-match v9.3 block made 57.2 decision attempts per match but only 22.7 confirmed deploys. The worst match
completed 8 deploys from 64 attempts and leaked 46% of generated elixir at cap.

The hand decoder always returns four unique names, even when the best and second-best assignments are within a
few hundredths. The engine then treated those guessed identities as stable facts, so SUPPORT/DEFEND/CYCLE could
repeatedly select the same stale slot and spend the match retrying cards the game refused.

## Fix — v9.4

`low_confidence_cycle=True` and `hand_gap_floor=0.15`:

- If the global hand gap is below 0.15, or every playable slot is ambiguous, skip name-dependent modes.
- With a threat, pick an affordable ready slot and place it between that threat and our tower. Identity is not
  required for the slot selection.
- Without a threat, cycle only affordable ready slots, rotate away from the previous slot, and use fixed safe lane
  targets.
- Keep the full v9.3 policy when the hand assignment is committed.
- Use `_LASTDEPLOY` only for name-based decisions; slot-level fallback has its own gap and rotation.

`runner.py` now attaches `Senses.hand_gap` to the decision state so the strategy can see frame-level ambiguity.

## Live verification

Two v9.4 matches:

| # | result | confirmed deploys | attempts | defends | duration |
|---:|---|---:|---:|---:|---:|
| 1 | loss | 29 | 39 | 0 | 200.5 s |
| 2 | win | 25 | 30 | 5 | 174.6 s |

Combined: **27 confirmed deploys from 34.5 attempts**, versus v9.3's **22.7 from 57.2**.

The first match exposed that the initial fallback skipped DEFEND; the final branch now uses slot-level defence
and the second match produced five DEFEND calls without returning to stale-name support loops.

## Remaining risk

- n=2 is an actuation smoke test, not a win-rate result.
- Defence volume is still below the eight-defend warning threshold in both matches.
- Low-confidence cycling can still spend a spell as a generic ready slot because the identity is unavailable.
  This is preferable to freezing, but the next fix should read the cost/type badge independently from identity.
