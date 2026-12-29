# TEAM-3000 — operations and feasibility plan

Target: 2317 → **3000** trophies (**+683 net**), tablet SM-X115 `R83W90N98RB`, v7.28.0, 30-match blocks.
Basis: 2026-12-29, 6 blocks (00:30–11:19), 89W–88L, 30 matches/block ≈ 75–95 min. `--attended` on.

## (a) Feasibility — what +683 actually requires

Ladder is ±30 per match, so `net/match = 30·(2p−1)`, `net/block = 900·(2p−1)`.
A 30-match block's net has SD ≈ 30·√30 ≈ **164 trophies** (≈ ±2σ = ±330), i.e. a single block tells you almost nothing.

| win rate p | net/match | net/block | matches needed | blocks needed | days @ 6 blocks/day |
|---|---|---|---|---|---|
| 50.0% (today) | 0.0 | 0 | **never** | **never** | ∞ |
| 52% | +1.2 | +18 | 570 | 19 | ~3.2 |
| 53% | +1.8 | +54 | 380 | 13 | ~2.1 |
| 54% | +2.4 | +72 | 285 | 10 | ~1.6 |
| 55% | +3.0 | +90 | 228 | 8 | ~1.3 |
| 58% | +4.8 | +144 | 143 | 5 | ~0.8 |

- Today: 89/177 = **50.3%**, 95% CI **42.9–57.6%**. Expected net over all 177 matches = **+30 trophies**. The campaign is
  currently flat: **at the observed win rate, 3000 is unreachable at any number of blocks.**
- Climbing requires a *sustained* edge ≥53%. Even that needs ~1,100 matches before the gain is distinguishable from noise
  (2σ).
- Time budget: 8 blocks/day is the practical ceiling (6 blocks took 10.8 h); 6–7 blocks/day ≈ 1.3–1.6 h each is the
  planning number. Best realistic case (55%): ~8 blocks ≈ 1.3 days of play. Realistic (52–53%): 13–19 blocks ≈ 2–3+ days.
- Honest read: this is a **policy-strength problem, not a grind problem**. Either lift win rate to ≥53–55% first
  (deck upgrade / policy change, validated across 2 blocks per DAILY-CYCLE.md), or accept low odds and expect a long
  campaign with long flat/negative stretches.

## (b) Block schedule and launch-at-boundary protocol

Existing automation (do **not** edit):

| thing | where | cadence | note |
|---|---|---|---|
| `cra-daily-upgrade` | Hermes cron `80854c0ad359` | 08:00 daily | claim → upgrade → launches `cra-daily-block.sh` detached |
| `CR free rewards` → `claim-cr-rewards.sh` | cron `72d5e86094c0` | 21:00 daily | `claim_rewards.py`, runs unattended |
| `cra-daily-review` | cron `62fceacd780d` | 11:15 daily | reads summary JSON |
| `cra-weekly-review` | cron `df8910bc19b7` | Sun 19:00 | trend/plan |
| `cra-blocks-3to5.sh` | `~/.hermes/scripts` | manual/queued | sequential blocks pinned to origin/main |
| `cra-teamB-3blocks.sh` | `~/.hermes/scripts` | queued | 3×30-match blocks, deck battle-ram-spawn |
| `cra-chain-blocks.sh <n> <suffix…>` | `~/.hermes/scripts` | manual | N-match blocks, aborts if block < N/2 results |
| `cra-next-block-911.sh` | `~/.hermes/scripts` | queued | waits for *script* exit, 60 s settle, launches next |

Recommended shape: **one supervised boundary between blocks, then let `cra-teamB-3blocks.sh`/`cra-chain-blocks.sh` run
3 blocks back-to-back**; do not stack claims/upgrades inside the chain. Withdraw the 08:00 upgrade block and 21:00
rewards cron from the block window, or run the chain in the 21:00–08:00 quiet window (00:30–11:19 was 6 blocks).

Launch-at-block-boundary protocol (per DAILY-CYCLE.md / UPGRADE-LOG.md / `cra-daily-block.sh`; `docs/block-launch.md` is
referenced by the task but does not exist in the repo — derive from scripts):

1. Wait for `cra-daily-block.sh` to exit (not just the bot): `pgrep -f autoplay` **and** `pgrep -f cra-daily-block.sh`
   both empty. Do not kill mid-match.
2. Settle ~60 s; screenshot; OCR `vision_ocr` and require lobby markers (`皇室通行券`), **no** `獲勝者`/`VS`/`再來一場`.
   If not lobby: `am force-stop com.supercell.clashroyale` → relaunch → wait 28 s → re-OCR.
3. Dismiss the result/`該選單包含…` bubble (400,950) before any tap.
4. Supervised claim sweep (only if cleared in step 2): `claim_rewards.py` free column / shop `免費！` / chest sequences,
   taps confined to x<320, y 400–1240; read gold/gems **before** and **after**; a no-change run is a failure, not "empty".
   Never the paid column or `升級！` (HK$88 sheet); gems stay ≥380.
5. Read trophy count from lobby OCR (y 200–340, 100–4000) — `trophy_delta` in results.jsonl is unreliable. Record
   before/after per block; verify delta against W/L×30 (± small placement bonus tolerance).
6. Launch next block only from the lobby: `CRA_MATCHES=30 CRA_SUFFIX=-b<N> CRA_DECK=… CRA_VERSION=… \
   ~/.hermes/scripts/cra-daily-block.sh`, detached. One writer to the tablet at a time.
7. After every 2 blocks: regenerate summary (`tools/block_summary.py … --scope last`) and check the stop/go criterion.

## (c) Guardrails that actually fired (2026-12-29)

- **pgrep pattern.** `pgrep -f "autoplay --deck"` (used by `cra-daily-block.sh`, `cra-teamB-3blocks.sh`,
  `cra-after-block30.sh`) **does not match** the live runner, which is invoked as `python -m autoplay --mode ladder
  --deck …`. Consequence: two "wait for the tablet" gates can pass while a block is running. Always gate on
  `pgrep -f autoplay` (or `pgrep -f "autoplay"` + `pgrep -f cra-daily-block.sh`). Do not patch the scripts; wrap the
  launch in your own supervisor that does the correct pgrep.
- **選卡對戰 draft trap.** From the Cards tab, a lobby bottom-nav tap can start a draft/challenge match. Recovery:
  `adb shell am force-stop com.supercell.clashroyale` twice (a single force-stop re-enters the match), wait ~100 s for
  forfeit, relaunch (`monkey -p com.supercell.clashroyale -c android.intent.category.LAUNCHER 1`), re-OCR lobby. Never
  tap 對戰 from the Cards tab to "look at the deck"; the challenge awards crowns (Lucky Loop) and no trophies.
- **Claim sweeps must not run during a live block.** Tablet is single-occupancy. The 21:00 rewards cron has no
  block-aware gate; if a block is live it either no-ops with `NOT in the lobby - refusing to tap (a match may be
  running)` or races the runner for taps. Check `pgrep -f autoplay` before starting any chain that crosses 21:00.
  The guard works (it refuses), but a refusal is not a claim — log it and re-run after the block.
- **Nightly rewards cron logs "NOT in the lobby".** Because it fires at 21:00, often during/after a block on the
  result screen; that entry is expected, not a bug. Treat only repeated NOT-in-the-lobby *while idle* as a fault.

## (d) Stop / go criterion (checked after every 2 blocks ≈ 60 matches)

Stop and reassess (do not keep burning blocks) if **any**:
- Net trophies over the last 60 matches ≤ **−30** (below 50% by more than one match), or cumulative net after
  4 blocks (120 matches) < **+50**. → win rate is not ≥53%; 3000 is not reachable. Fix policy/deck, then restart the clock.
- Cumulative net after 12 blocks (360 matches) < **+150** → at best ~52%, ETA > 2 weeks; decide whether to continue.
- Trophy count falls **below the arena floor** (the pre-2317 arena threshold; `cra-trophies.sh`/leaderboard read) —
  stop immediately to protect the arena tier; also stop if trophies < 2200 (safety floor).
- Three consecutive blocks with < 25 recorded results, or any block that fails to end in the lobby.
- Win rate < 45% over any 60-match window (a regression from a change → revert per DAILY-CYCLE 2-block rule).

Go (continue) if: net > 0 over last 60 matches **and** cumulative net over last 120 matches > +60, and tablet is in
lobby. Re-evaluate every 2 blocks; hard ceiling 8 blocks/day.

## (e) Risk register

| risk | likelihood | impact | mitigation |
|---|---|---|---|
| Win rate stuck at ~50% (no net climb) | high | fatal to goal | 2-block review gate (criterion d); only keep a change if direction holds across 2 blocks; upgrade copy-ready deck cards first |
| Time (each block 75–95 min; 8/day ceiling) | high | delays | chain 3 blocks detached (`cra-teamB-3blocks.sh`), run in 21:00–08:00; accept 1.3–2+ days |
| Phone lock / screen timeout / Bixby | med | block stalls | disable lock (keep awake), `svc power stayon` on while charging; block script already force-stops and relaunches once |
| Network drop | med | match loss/desync | Wi-Fi on 5 GHz near router; if a block records < N/2 results, chain aborts; re-launch from lobby |
| Local LLM hub :9010 503 `no engine active` | med | review steps fail (not the game runner) | hub is not in the block path; retry after engine switch, `qwen4_engine_watchdog.py` cron every 5 min; no claim/upgrade work while a block is live |
| ADB disconnect / device offline | med | runner stuck | `adb devices` before each launch; `adb reconnect` / cable reseat; never kill mid-match — wait, then lobby-check and force-stop |
| Draft trap (選卡對戰) | low | lost crowns/time, stuck match | never tap 對戰 from Cards; recovery = force-stop ×2 + 100 s + relaunch |
| pgrep race (waiter misses `--mode ladder`) | med | two blocks overlap | gate on `pgrep -f autoplay` + `pgrep -f cra-daily-block.sh`, own supervisor before launch |
| Claim cron overlaps a live block | med | wasted claim / tap race | check pgrep before 21:00; re-run claim sweep after block; verify gold/gem delta |
| Unattended ranked play vs Supercell ToS | — | account risk | private account, `--attended` nominal; accepted risk per DAILY-CYCLE.md |

## Bottom line

Feasible only if the win rate moves to ≥53–55%. At today's 50.3% (89–88, expected +30 over 177) the campaign has
**zero expected gain**; the first job is a policy/deck lift validated over two blocks, then 8–19 blocks (≈1.3–3 days)
of 30-match blocks at 6–8 blocks/day, supervised at every boundary, with the guardrails in (c) and stop/go in (d).
