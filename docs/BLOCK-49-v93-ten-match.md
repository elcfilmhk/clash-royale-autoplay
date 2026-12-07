# Block 49 — v9.3 ten-match performance

Date: 2026-12-07  
Device: Samsung SM-X115 `R83W90N98RB`  
Strategy: `v9.3.0` (spells on)  
Deck: `current-ladder`  
Capture: `CRA_DUMP=1 CRA_ONNX_UNITS=1`

## Result

**10 matches: 4W–6L (40%).**

| block | record | avg confirmed deploys | avg defends |
|---|---:|---:|---:|
| first five | 1W–4L | 19.8 | 11.0 |
| second five | 3W–2L | 25.6 | 8.6 |
| combined | **4W–6L** | **22.7** | **9.8** |

Average duration was **177.9 s**. The bot made **57.2 decision attempts** per match but completed only
**22.7 confirmed deploys**. This gap is the dominant operational finding in the block.

## Match records

| # | result | confirmed deploys | attempts | defends | duration | trophy |
|---:|---|---:|---:|---:|---:|---:|
| 1 | win | 22 | 32 | 5 | 174.4 s | +30 |
| 2 | loss | 17 | 46 | 9 | 146.7 s | -29 |
| 3 | loss | 26 | 64 | 13 | 190.1 s | -29 |
| 4 | loss | 26 | 89 | 15 | 200.4 s | unknown |
| 5 | loss | 8 | 64 | 13 | 144.0 s | unknown |
| 6 | win | 23 | 28 | 1 | 174.6 s | unknown |
| 7 | loss | 26 | 60 | 10 | 172.9 s | unknown |
| 8 | win | 27 | 58 | 10 | 200.6 s | +30 |
| 9 | win | 24 | 55 | 6 | 173.8 s | +32 |
| 10 | loss | 28 | 76 | 16 | 201.2 s | -29 |

Known trophy deltas sum to **+5**; four rows had unreadable deltas.

## Findings

1. **Hand identity / deploy confirmation is still the main failure.** Match 5 produced only 8 confirmed
   deploys from 64 decisions and leaked 46% of generated elixir at cap.
2. **Attempt count is not action count.** The fixed metric now reports confirmed plays separately from
   attempts, retries, give-ups and unaffordable decisions.
3. **Defence-starvation warning fires both ways.** Match 6 won with only 1 defend; match 10 lost with 16,
   so a simple defend-count threshold is not a promotion signal.
4. **One stale-screen attempt was correctly discarded** before match 6 of the second block: 43 s,
   4 confirmed deploys, no result recorded.
5. **The spell branch did fire**, including measured 2–5 unit Fireball clusters, but the match transcripts
   also show long stretches where the hand reader replayed stale slot identities instead of acting.

## Interpretation

The 10-match sample is too small to judge v9.3's policy quality: 4W–6L is compatible with the existing
~40% band. It is large enough to reject the claim that the current actuation path is healthy. Confirmed
deploy rate, elixir leaked at cap, and hand-read confidence should be fixed before another policy block is
treated as a strategy experiment.
