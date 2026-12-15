# Strategy review — two modes, one bot (2026-12-13)

Review after the game changed under us. The tablet no longer offers one ladder: the same 對戰 tab now leads to at
least two modes with different objectives, and the bot was written for one.

## What is actually on the tablet

| mode | entry | objective | reward | measured evidence |
|---|---|---|---|---|
| Ladder | 對戰 | crowns/towers, trophies | trophies | 638 matches, 47.2% [43.3–51.1], trophies +30 per win |
| Campaign | 每日額外獎勵 | **gold** (ours vs theirs), timed run | 禮物代幣 (gift tokens) | 4 battles, `gold ours 4639 / theirs 14711`, `trophy None`, result screen `時間到，沒有禮物代幣` |
| Event draft | 選擇隨機事件 (inside campaign) | timed two-option card-modifier draft, 0:44–1:26 per pick | modifier or a skip token (`下次獲得兩個隨機事件！`) | 6 event screens in one 10-match run |

The campaign result screen reads 獲勝者 / 獎勵 / 額外獎勵 and its scoreboard is gold, not crowns. Lobby shows 11 trophies
(was 1,129 before the change), 122,857 gold, 520 gems, Royal Pass 5/20, 新謎題！.

## Three mismatches, in order of expected gain

1. **Wrong objective.** The strategy is crown-driven: push Giant, defend towers. In campaign the score is gold, and we
   lost with 32 and 37 deploys (1,708 vs 1,963 and 4,639 vs 14,711) — high activity, wrong target. Efficient cycling and
   trading elixir for damage/gold beats tower racing when the clock is the limit.
2. **Events were skipped blind.** Six event screens were skipped with 跳過選擇, spending skip tokens and leaving free
   modifiers on the table. An option that upgrades a card actually in the deck is worth more than a skip.
3. **No mode router.** The bot assumed ladder: it had no state for the event screen, no gold-objective branch, and
   counted the draft's countdown as match time (6 stale discards in one block).

## What changed today

* `autoplay/meta.py` — screen classifier (`purchase / event / result / lobby / battle`), campaign-event chooser
  (matches option text against the Chinese names of the eight deck cards via `data/collection.json`; picks the option
  that buffs a deck card, skips when neither/both match), and `safe_claim_target()` which refuses any screen carrying a
  purchase token. 8 tests.
* `runner._handle_event_screen()` now uses the chooser instead of always tapping 跳過選擇. 205 tests pass.

## What to do next (ranked, each measurable)

1. **Mode-aware strategy profile.** Detect the mode from the lobby at series start (`每日額外獎勵` present → campaign).
   Ladder: current crown strategy. Campaign: gold profile — cheaper cycle, defend only what threatens a tower, keep
   elixir below cap. Measure gold share per match before/after.
2. **Resource loop.** Already built, just not scheduled: `tools/claim_rewards.py` (claims + scrolls every panel, refuses
   purchase screens), `tools/upgrade_deck.py` / `upgrade_plan.py` (spends gold, never gems). Run claim → open → upgrade
   after each block; log gold/card levels per day so the upgrade curve is visible.
3. **Deck policy.** Keep spear-giant for ladder (only deck with 638 matches of evidence). Keep battle-ram-spawn as the
   upgradeable option (Cannon 114/100, Ram 26/20, Arrows 16/4, Hut 65/2) and only switch when its levels match — then
   run a 100-match block to see whether B's 46% [23–71] is above A's 47%.
4. **Campaign measurement.** Log per battle: mode, gold ours/theirs, tokens, event choice taken (option vs skip).
   After ~20 campaign battles ask whether picking an event beats skipping on gold.
