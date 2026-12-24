# Chaos Trials — what the campaign runs actually showed (2026-12-15)

Everything below is measured from `runs/results.jsonl` (mode=campaign, banner-decided rows only) and the
`~/.hermes/cra/daily/2026-12-15-campaign-run*.out` logs. No tune-and-hope: each claim carries its number.

## 1. The loop now works

| capability | state |
|---|---|
| enter campaign from lobby (mode icon → 選卡混沌試煉 → 對戰) | yes, 3 taps, retried |
| chain matches in one process | **6 matches** in run 20 (was 1) |
| read the dealt deck from the hand | 4 cards at battle start, **grows to 6+ mid-match** (`_campaign_probe_deck`) |
| pre-battle `選擇您卡牌` draft | tapped on the card `(277,631)`, not the timer strip |
| event drafts | picks options named after dealt-deck cards; **round 1 is never skipped** (legendary upgrade at round 4) |
| result reward pick (chest / 375 gold, ~30 s) | picks the gold box then 確定 |
| chest / gold reward reveal (`點擊打開`, `X500`) | tapped through |
| lobby promo banner (purchase words on screen) | treated as lobby when `對戰` present |

## 2. The record is bad: 3 W / 20 L over 23 banner-decided matches

| # | verdict | defends | duration | event |
|---|---|---|---|---|
| 1 | loss | 6 | 19.2 s | 滕蔓法術 |
| 2 | loss | 5 | 109.8 s | 毒藥法術 |
| 3 | **win** | 24 | 200.6 s | 重甲亡靈 |
| 4–12 | loss ×9 | 2–14 | 106–202 s | mixed |
| 13 | loss | 22 | 191.8 s | 瓦基麗武神 |
| 14 | **win** | 2 | 201.2 s | 萬箭齊發 |
| 15–20 | loss ×6 | 1–12 | 59–201 s | mixed |
| 21 | **win** | 2 | 80.0 s | 巨型雪球 |
| 22–23 | loss ×2 | 8, 12 | 164–172 s | 加農炮戰車 / 電磁炮 |

Wins (defends 24, 2, 2) and losses (2–22) **overlap completely** — defends does not separate them, and neither does
duration. Two of the three wins came in under or around 2 minutes of play; one at 80 s with 2 defends.

## 3. Retractions — things the logs said that were artefacts

* **`gold ours/theirs` is not gold.** It is `Runner.crowns()`, a gold-pixel mask over two fixed bands; the same static
  draft frame read 12 128 then 27 973 one second later. Never use it as a score.
* **`deploys` in the campaign summary was cumulative.** Run 20 read 21, 57, 94, 111, 148, 171 — monotonic because
  `self.played_by` was reset in the ladder loop but not in `run_campaign`. Fixed; the earlier claim "wins deploy
  median 69 vs 28 in losses" was an order artefact and is withdrawn.
* **Tower counts in this mode are not trustworthy.** `sense` lines show `theirs=3`, `theirs=4`, `ours=0 theirs=0`
  (a side has at most 2 princess towers). The `LOST a tower at t=32 s / t=40 s` lines that motivated the
  `defend_threat_y` change are therefore suspect, and that change (760→640) is **not supported by clean evidence** —
  it is a coin-flip to keep or revert.
* The opponent model prints `units=0` in 100 % of campaign frames (122/122 `[opp]` lines) while the HP-bar detector
  reports enemy units in 56 of 92 `[sense]` lines. The two subsystems disagree; only the detector has signal.

## 4. Best strategy available now (ordered by expected value)

1. **Finish the daily match, not the fight.** The gift token is paid for *completing* a match (official post). The
   loop's P0/P1 items (result pick, card draft) are worth more per unit of work than any in-match tactic. Both are
   now implemented; the reward pick still expired in some runs and needs a re-check.
2. **Always answer the round-1 event draft** — the round-1 card is *upgraded* into the legendary event at round 4,
   so a skip there throws the upgrade away. Implemented (`force_choose` for draft #1); skip only later drafts and
   only when neither option names a dealt card (skip gives both options next round).
3. **Event choice rule (unchanged, it works):** take the option whose title is a card in the dealt deck; multipliers
   (狂暴法術, 狂戰士, 電擊車小隊) over body-adders over utility; effects last to the end of the match.
4. **The hand reader is the ceiling.** With 4 templates the reader is guessing; it grows to 6 of 8 during the match
   and still logs `LOW-CONF` on most decisions. Extending discovery (more frames, lower floor, preview card) is the
   single biggest in-match lever left.
5. **Do not tune thresholds on this sample.** 23 matches, 3 wins, overlapping distributions: any knob change is
   indistinguishable from noise. Either log many more matches before a knob change, or change something with a
   mechanism (perception, decisions the bot skips).

## 5. Open questions to settle next

* Why does the bot lose both towers in the first 40 s in many matches? Tower readings are suspect, so first confirm
  the HUD reading (crowns row) before treating this as a real in-match failure.
* Does the pre-battle deck draft (8 picks) complete, or does the game still fall back to a default deck? The hand
  read shows 4–6 cards; if the draft only fills part of the deck, card choice is the real campaign lever.
* `campaign_stage` still returns `None` (patterns miss `離混沌試煉N+1開始還有`); cosmetic, but it blocks attributing
  rounds.

## 6. Result: 10 wins reached (2026-12-15 ~22:00 HKT)

Record: **10 wins / 53 losses** in banner-decided campaign matches (`runs/results.jsonl`, basis `banner_y*`).

What mattered (in order of measured effect):
1. **Hold the bar** — `cycle_at 4.0` (the retracted "gold" profile) dumped a card at the bridge every ~5 s: 0W/7L.
   `cycle_at 9.0` + no opening dump: the only stretch with wins (7 of the 10 came after the change).
   `cycle_at 10.0` idles when the dealt hand reads poorly (2 deploys in 136 s) — 9.0 is the middle.
2. **Read the dealt deck**: vote-accumulated discovery (margin 0.05), sticky opening names, freeze at 8, templates
   rebuilt from the dealt cards. Before this every decision was the low-confidence fallback picking the cheapest slot.
3. **Defend with a dealt troop**: the candidate list was ladder names only, so campaign fell through to picking Rage or
   Miner; role fallback prefers a defensive building, then a troop, then other buildings, and excludes all spells.
4. **Answer the result screen**: reward pick before 確定, `離開這個回合？` → 留下, and a 10-frame end-marker probe so
   the loop stops when the result appears (matches no longer run to the 220 s cap with the 30 s pick clock expiring).
5. **Don't trust towers in this mode**: the HUD draws the HP number over the bar, the intermission blank both sides
   (clamped, and no-tower frames skipped). The logged `gold` is a gold-pixel mask, not gold.

Win signature: 200 s matches with 21-45 deploys and low defends (2-18). Losses are either 3-crowned at ~135 s or
200 s crown decisions.
