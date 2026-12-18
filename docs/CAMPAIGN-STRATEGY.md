# 混沌試煉 (Chaos Trials) — rules, evidence, decision policy

Scope: rules and a decision policy for the campaign mode the tablet has been running since 2026-12-13, worked out
from logs, OCR'd frame sequences and the official season notes. Analysis only — nothing here was measured on the
device for this document.

**Evidence used**

| source | what it is |
|---|---|
| `/tmp/camp/0001–0150.png` | 150 frames, 2026-12-15 11:45–11:52, ~2.9 s apart. Three near-complete sessions (result → lobby → queue → card draft → event draft → trials → result). OCR text cached in `.hermes/cache/scratch/camp_ocr.json`. |
| `/tmp/one/0001–0060.png` | 60 frames, 2026-12-15 11:14–11:18. Same loop, a second session. OCR in `one_ocr.json`. |
| `~/.hermes/cra/daily/2026-12-13-campaign{2,3}.out`, `2026-12-14.out`, `2026-12-15-onegame.out` | bot logs: 78 "episodes" that ended on an event screen, 10 stored campaign rows in `runs/results.jsonl`. |
| `runs/miss-*.jpg` | OCR frame dumps of the screen the bot was looking at when a trial ended. |
| Clash Royale season post (ZH, 2026-12-02, "全新主題季：節日大作戰！", supercell.com/en/games/clashroyale/zh/blog/release-notes/) | official rules text for 混沌試煉: 選卡混沌試煉 runs 12月7–21日, 4 rounds of events, round-1 pick upgrades to a legendary event at round 4, effects last to the end of the battle, plus the daily gift-token step. Quoted below where used. |

**Labels.** `measured` = read off a frame, a log line, or a computation over them. `official` = game-publisher text.
`inferred` = my reading of the above; a numbered measurement that would settle it is in §5.

---

## 0. TL;DR

* 混沌試煉 is **選卡混沌試煉 (Draft Chaos Trials)**, not a stage campaign. One match = **one 3:00 battle** that is cut
  into **four 44-second trials**; between trials the game interrupts and offers a **隨機事件 draft** (5–6 s).
* Before the battle you **draft your own 8-card deck** from pairs (選擇您卡牌, 26–28 s). The bot has been letting that
  timer expire (`請先選擇卡牌`), so it plays with whatever deck the game falls back to — that is the whole reason the
  deck looked "random per stage".
* Nothing advances a stage but **the clock**: the 0:44 countdown runs out and trial N+1 begins. Wins, towers and gold
  do not move the loop. The match ends at 3:00 **or** when a King Tower falls (`對戰結束！`), then a result screen.
* The result screen is **not scored on gold**. It shows 獲勝者 (crowns), a pick-one 獎勵 (chest vs 375 gold), and a
  **~30-second timer** to lock that pick; let it run out and it prints `時間到，沒有禮物代幣`. The "gold ours/theirs"
  in the logs is a **gold-coloured-pixel count** (`Runner.crowns()`), not gold. The earlier review's "gold objective"
  was an artefact of that counter — see §3.
* The two leaks that matter, in order: (1) the bot never answers the result-screen pick in time, so the daily
  token/獎勵 is lost; (2) the bot never answers the card draft, so it plays a deck it did not choose. Event picks are
  third.

---

## 1. The loop, screen by screen

One "daily" run, from the 11:45 capture. Times are frame-clock deltas (frames are ~2.9 s apart).

| step | screen (OCR marker) | what it is | frame evidence |
|---|---|---|---|
| 1 | lobby (`對戰`, `皇室通行券`, `新謎題！`) | entry tile 每日額外獎勵 is pressed (per the 12-13 session; see open question O1) | 0005–0006 |
| 2 | `搜尋對手` | matchmaking | 0007–0009 |
| 3 | `選擇您卡牌` + `離對戰開始還有：25秒` | **deck draft**: two cards side by side (costs shown under each), 8 slots to fill; one tap → next pair; timer 25→1 s | 0010–0018 (25→2 s over 8 frames ≈ 23 s) |
| 3b | `請先選擇卡牌` | printed if the 26 s ran out with no pick — the battle then starts with no deck of your own | 0146 |
| 4 | `選擇隨機事件` (draft #1) | two modifiers, stacked vertically (title/subtitle/effect), plus `跳過選擇`; timer 6→0 s | 0023–0025 |
| 5 | battle, trial 1 | `離混沌試煉2開始還有 0:44` + `剩餘時間 2:56`; hand, elixir, 下一張 | 0026–0040 (0:44→0:01) |
| 6 | `選擇隨機事件` (draft #2), header now `混沌試煉3` | same layout | 0041–0043 |
| 7 | battle, trial 2 | `離混沌試煉3開始還有 0:44`, `剩餘時間 2:11` | 0044–0055 (0:44→0:15) |
| 8 | **result**: `對戰結束！` → `獲勝者！` | `獎勵` = two boxes (chest / coin stack "375"), `對方已選擇，該你囉！`, countdown 30→0, `確定` | 0117–0118, 0119–0128 |
| 9 | `時間到，沒有禮物代幣` | what the result screen prints if the 30 s pick expired | 0128 (countdown 28 at 0118 → 5 at 0126 → expired 0128) |

Second capture (11:14) shows the same loop with the same numbering (draft headers `混沌試煉2`, `3`, `4` at
`剩餘時間` 2:56, 2:11, 1:26): `/tmp/one/016` → `029` → `042`.

### The timers

| timer | value | what it counts | evidence |
|---|---|---|---|
| `剩餘時間` | **3:00** | the whole battle. Runs only during trials (frozen through drafts: 2:56 at draft #1, 2:11 at draft #2, 1:26 at draft #4). 4 trials × 44 s = 176 s fits a 3:00 match. | measured: 0023 (2:56) → 0044 (2:11) → 041 draft#4 (1:26) |
| `離混沌試煉N開始還有` | **0:44** | time to the **next** trial. Its number is N+1 while you are in trial N (in trial 1 the header says 試煉2; in trial 2 it says 試煉3). Always restarts at 0:44 after a draft. | measured: 0026 (試煉2, 0:44) → 0044 (試煉3, 0:44) → 0106 (試煉3 at draft, 0:44) |
| draft timer | **5–6 s** (reads `6秒`, `5秒`, then `3秒`, `1秒`, `0秒`) | 選擇隨機事件 only. 4 drafts per match (official: 第1–4輪). | measured: 0041 6秒 @t+0 → 0043 1秒 @t+5.7 s |
| card-draft timer | **26–28 s** (reads `25秒`…`1秒`; once `28秒`) | 選擇您卡牌 | measured: 0073 28 s → 0082 2 s; 0134 24 s → 0142 1 s |
| reward-pick timer | **~30 s** (number under the gift box: 28, 25, 22, 20, 8, 5) | the 獎勵 pick on the result screen | measured: 0118→0128 = 29 s wall clock |

The `①2秒` / `③6秒` that OCR emits is the timer-ring glyph plus the seconds, not a separate 2-second timer. The last
value the bot sees is usually 2 s or 1 s, which is why 2 s looked like the budget.

### What advances a trial — and what ends the match

* **A trial ends when the 44 s runs out, nothing else.** All 78 trial-ending episodes in the campaign logs end
  0–5 s after 44 s (durations >20 s: n=67, mean 43.6 s, 40–49 s), and every one of them is followed by
  選擇隨機事件. Losing a tower mid-trial does not end it (2026-12-13 log: `LOST a tower at t=42.6s`, then `match over
  after 44s`, then draft). Winning does not end it either. → `measured`.
* **The match ends at 3:00 or when a King Tower falls.** `/tmp/camp/0117` prints `對戰結束！` two seconds after
  frame 0115 still read `剩餘時間 1:52` — i.e. mid-clock — and the result screen (0118) follows immediately with
  the opponent on 3 crowns. The other early-ended session in the 11:45 capture ends the same way: 0055 still reads
  `剩餘時間 1:39`, 0057 is the VS card, 0058 is already the result. → `measured` for the early end (twice);
  `inferred` that it is a King Tower kill (the frames show `敵方` and a tower count, not which tower).
* **Round 4 is not a normal draft**: official text says "到了第4輪隨機事件時，你在第1輪的選擇會自動升級為傳奇隨機事件"
  — the card you picked in round 1 gets a merged common+rare+epic "legendary" event. This is the single most
  important pick in the match. → `official`, not yet seen in a frame.

**Correction to the brief:** the stage header is not "離混沌試煉3開始還有" with 0:44 *and* 1:29. Those are two
different clocks on the same row: 0:44 is the trial countdown (always 0:44 at the start of a trial), 1:29 is
`剩餘時間` for the whole match. `1:26`/`1:29`/`2:11` are match-clock values at the 4th, 3rd and 2nd draft.

**Correction to the brief (2):** `每日額外獎勵` did not OCR on any of the 150 lobby frames (lobby reads `對戰`,
`皇室通行券`, `新謎題！`). The entry label is taken from the 12-13 session; it is not re-verified here (O1).

---

## 2. What each screen is *for* (the decisions)

| screen | the decision | consequence if you miss it |
|---|---|---|
| `選擇您卡牌` | choose 8 cards from pairs | deck is the game's fallback; events that name other cards do nothing |
| `選擇隨機事件` | take one of 2 modifiers, or `跳過選擇` | at 0 s the game resolves the draft itself (assumed auto-pick; M8) |
| `選擇隨機事件` after a skip, header `兩個隨機事件都是你的！` | none — both apply; **no `跳過選擇` is shown** | — |
| result `獎勵` | pick chest or gold, then `確定` | `時間到，沒有禮物代幣` — nothing paid |
| `離開這個回合？` dialog | **always 留下** | "雙方都不會獲得禮物代幣" — the round and the token are forfeited |

`跳過選擇` text: `下次獲得兩個隨機事件！` + `（最多可跳過1次）`. Its effect is real and visible: 21 of the 78
event-screen exits in the logs carry `兩個隨機事件都是你的！`, which is the header of a draft where both options are
granted and there is no skip button. → `measured`.

---

## 3. Scoring: what is actually measured

**The result screen (frames 0001, 0058, 0119, 0128) shows, top to bottom:**

* `獲勝者！` + **crowns** — three gold crowns on the winner's stack, empty blue cushions on the loser's. Both
  campaign results in this corpus are 3–0 for the opponent (JOHN / LEO / Alex_11 / edgar against our `123456`); an
  earlier result frame (`runs/miss-131552.jpg`) shows 2–0, so the crown row is a real crown count, not a fixed
  emblem.
* `獎勵` — **two pickable boxes**: a chest (2★) on the left, a gold-coin stack labelled **375** on the right.
  `對方已選擇，該你囉！` sits over them: the opponent locks first, then it is your turn.
* a **Gift-box counter** with a number that counts **down** (28→25→22→20→…→5) and ends in
  `時間到，沒有禮物代幣` when it hits 0.
* `確定`.

**Gold is not the score.** There is no numeric score, gold total, or damage readout on the battle HUD, the draft, or
the result (checked on 60 + 150 OCR'd frames; the only numbers are tower HP, elixir, card levels, timers and the 375
reward). What the logs print as `gold ours/theirs` comes from `Runner.crowns()`: a mask of gold-coloured pixels
(`R>195, G>140, B<110, R-B>90`) summed over two fixed bands, y 170–360 ("theirs") and y 540–730 ("ours"). Proof
that this is screen geometry, not gold:

| frame | what it is | `crowns()` top / bottom | matches a logged value? |
|---|---|---|---|
| `/tmp/one/001` | result, opponent 3 crowns | 14697 / 0 | ≈ the 14535, 14514, 14669, 14678, 14658 rows |
| `/tmp/one/056` | lobby | 22515 / 20724 | no (lobby is 20k+) |
| `/tmp/one/042` | event draft (火球 / 野蠻人小屋) | 12128 / 24746 | ≈ the 41231/38001 and 21010/38789 "win/loss" rows |
| `/tmp/one/043` | same draft, 1 s later | 27973 / 16949 | counter moves 13k between two frames of one static screen |

So the counter is dominated by whichever screen the bot happens to be reading, and `verdict` falls back to
`gold_bottom > gold_top` on any frame without a 獲勝者 banner. Two "wins" in the campaign logs were recorded on frames
that could not have been result screens. **Treat every logged `gold ours/theirs` for 2026-12-13..15 as invalid.**

**Trophies.** `trophy_delta` is `None` in all 10 campaign rows and the lobby frames show no rating number at all
(`123456 無部落` is the account name, the same string as the bottom of every VS card). The mode pays 禮物代幣 /
獎勵, not rating. → `measured`.

**What the bot actually did (10 stored rows, 08:35–11:48 on 2026-12-15)** — the ladder `spear-giant` profile,
`LOW-CONF CYCLE` at (330,600)/(470,600), never a card draft, always `跳過選擇` on 12-13:

| time | exit frame gave | deploys | defends | dur | row verdict |
|---|---|---|---|---|---|
| 08:35 | 獲勝者 at y=145 (opponent top) | 18 | 6 | 45.4 s | loss |
| 08:38 | gold-fallback (not a result screen) | 12 | 11 | 44.7 s | "win" |
| 08:53 | gold-fallback (not a result screen) | 9 | 8 | 48.5 s | loss |
| 08:56 | 獲勝者 at y=144 | 8 | 0 | 45.4 s | loss |
| 09:04 | gold-fallback (not a result screen) | 32 | 6 | 48.3 s | loss |
| 09:13 | 獲勝者 at y=144 | 37 | 12 | 33.8 s | loss |
| 10:19 | gold-fallback (draft screen: 17/1036) | 13 | 8 | 48.7 s | loss |
| 10:23 | 獲勝者 at y=144 | 16 | 2 | 42.8 s | loss |
| 10:28 | 獲勝者 at y=145 | 20 | 7 | 49.7 s | loss |
| 11:48 | gold-fallback | 8 | 2 | 46.9 s | "win" |

Activity was high (8–37 deploys, up to 43 deploys/min in other episodes) and the one thing never done was sitting on
the result screen: every result that was captured ended in `時間到，沒有禮物代幣` because the 30 s pick was left
alone. 33 of 78 event exits were `跳過選擇`; 21 later drafts showed `兩個隨機事件都是你的！`.

---

## 4. Decision policy

Ranked by what the evidence says is worth the most. The first two are free money; the third is tactical.

### P0 — never let the result screen expire (≈30 s)

1. On `獲勝者` / `獎勵`, **tap one of the two reward boxes first**, then `確定`. The bot's current `dismiss()` only
   knows `確定`; tapping 確定 without a box selected leaves the choice unlocked (frames 0119–0126: repeated 確定,
   counter still falling, then `時間到，沒有禮物代幣`).
2. Choose **gold (375)** when the account is saving for a named upgrade (`data/collection.json` / `upgrade_plan`),
   else the **chest** (cards + gold, no number shown). Any locked pick beats expiry; the tie-breaker is policy
   taste, not evidence (§5 M4).
3. Never answer the `離開這個回合？` dialog: `留下`. It says in plain text that 離開 forfeits the token for both
   sides, and frames 0060/0063/0066 show it being popped repeatedly inside the 30 s window.
4. Budget: snap → OCR → tap must fit ≤2 s per poll and the whole answer ≤10 s, because OCR is 0.6–0.9 s and the
   window is 30 s. One snap, pick the box's centre, tap, verify, tap 確定.

### P1 — answer the card draft (26–28 s, once per match)

* The event pool is drawn from the whole card pool and buffs **one named card**. A deck you did not choose means
  most events name cards you cannot play. This is why 21 of 78 exits show double-events that changed nothing
  visible: the bot had skipped its way into a deck it did not control.
* Draft for **a cheap cycle plus one win condition**: at least four 1–3 elixir cards so elixir is never capped, one
  tower-killer, one spell that can hit a tower. Level does not carry over from the account (a drafted 加農炮 read
  `1級`, a 皇家快遞 `11級`) — pick on cost and role, not on level.
* One tap per pair, left option if the hand reader cannot name either within ~1 s; eight picks in ≤20 s (the eight
  slots are inferred from the 8-card deck — the static frames only ever show one pair). If the timer is
  under 4 s and you have not finished, keep tapping: `請先選擇卡牌` means no deck at all, which is worse than any
  8-card deck.
* Log the 8 drafted card names into the match row — every event-pick decision below depends on them.

### P2 — the event pick

Rule set, in order:

1. **Round 1 is the pick that matters.** The round-1 card becomes the legendary event at round 4 (`official`).
   Pick the card you will deploy most often across the remaining three trials: the win condition, then the
   tower-damage spell, then the cheap cycle card. Not the first option, not the cheapest.
2. **Match the option's title to the drafted deck.** The option title is the card name (`火球`, `野蠻人小屋`,
   `女巫`, `狂暴法術`, `黑暗王子`, `飛斧屠夫`, `加農炮`, `騎士`…); the second and third lines describe the effect.
   An option naming a card outside the 8 is worth zero. `autoplay.meta.choose_event*` already does this by Chinese
   card name; it currently reads the *bot's ladder deck* (`cards.DECK`), not the drafted deck — it must read the
   cards drafted in P1.
3. **Prefer effects that multiply a card you already want to play, not cards that add a new one.** The effect lasts
   until the end of the match (`official`: "效果會持續到對戰結束"), so a buff on a card that leaves your hand never
   comes back to bite you; a buff on a card you refuse to play is wasted. Observed effect vocabulary, by card:
   * damage/speed multipliers: 狂暴法術 `超級狂暴加成和3倍傷害`; 狂戰士 `攻擊速度+100%。傷害+50%`;
     熔岩獵犬 `攻擊速度+700%`; 電擊車小隊 `攻擊速度+120%`; 煙火射手 `二段射擊會分裂為三段射擊`;
     飛斧屠夫 `斧頭x4`; 黑暗王子 `衝鋒時重置護盾`; 騎士 `生命值+100%、速度-50%`
   * added bodies: 女巫 `召喚骷髏守衛`; 野蠻人小屋 `召喚精銳野蠻人`; 骷髏召喚 `召喚骷髏守衛`;
     皮卡超人 `3個迷你皮卡`; 閃電精靈 `3個閃電精靈`; 精銳野蠻人 `擊殺後升級並狂暴`; 哥布林小屋 `哥布林派對小屋`;
     聖水收集器 `雙倍聖水 / 被摧毀時召喚戈侖石人`; 地獄飛龍 `射程-100%`; 飛龍寶寶 `移動速度+100%、攻擊速度+100%`;
     鳳凰 `鳳凰蛋孵化時間-75%`
   * spells: 火球 `停下、掉落、翻滾（旋風法術和火球組合）`; 萬箭齊發 `迷你火球萬箭齊發`; 地震法術
     `每次震動額外傷害並擊退`; 電擊法術 `風暴打擊`; 巨型雪球 `減速+300%`; 冰雪精靈 `凍結8秒`
   * control/trick: 漁大師 `魚鉤無限距離`; 幻影刺客 `擊殺後複製`; 加農炮 `立即爆炸的範圍傷害`
   In a mode with no gold score, the multiplier events on the cards you actually cycle (狂暴法術, 狂戰士,
   電擊車小隊, 火球) are the ones that can plausibly swing a tower; body-adders are second; utility (life steal,
   slows, shields) third.
4. **Skip only when both titles are outside the deck** — and then only once per match, remembering that the next
   draft gives both options for free. Skip is not "no pick"; it is "spend the one skip to double the next round".
   If either option names a deck card, take it even if the effect looks weak: a small buff is better than a token
   that may be needed to rescue the round you cannot use.
5. **Headers that disable the decision:** `兩個隨機事件都是你的！` means both apply and there is no `跳過選擇` — do
   not look for the skip token, do not treat its absence as "unknown screen".
6. **Timer:** the interface allows 5–6 s. The bot sees 6 s and then 3 s, 1 s, 0 s. One snap + one OCR + one tap,
   no retries, no second OCR after the tap; if the first tap misses, tap again at the same point rather than
   re-reading. If the frame still shows `選擇隨機事件` after 2 s, re-tap the same block.

### P3 — playing for the win (this is what replaces "play for gold")

* The win condition is **crowns / King Tower**, each trial 44 s, whole match 3:00, victory when a King Tower falls
  or when crowns lead at time. There is no gold to farm and no capture mechanic.
* A tower that falls **mid-match is permanent** across trials — the arena is the same match, not a new stage — so
  damage done at 0:30 is still there at 2:00. That makes a 44 s all-in push more valuable than in a 3:00 ladder
  match: anything left on a tower when the draft opens still counts.
* The drafted deck is not the ladder deck. Do not call the ladder placement/elixir policy blindly: it reads the hand
  and will place cards it cannot name. Fall back to entry-level rules: cycle the cheapest 4, hold the spell for a
  full-elixir push, and never sit on 10 elixir through a draft (a draft freezes the clock but not the hand).
* If the goal is only the daily token, winning is optional: the token is paid for *completing* the match
  (`official`: 完成每日對戰後，你會獲得一枚禮物代幣), so P0/P1 are worth more than any tactical edge.

---

## 5. Measurements that settle each claim

| # | claim | measurement |
|---|---|---|
| M1 | trials are 44 s and the loop is clock-driven | already measured on 67 episodes (40–49 s, mean 43.6) + frame countdowns. To close it: record one full match's frame OCR with timestamps and report draft start→battle start per round; check the 44 s never shortens on a tower kill. |
| M2 | result screen crowns are the real score | sample 20 campaign results, OCR the crown row per side, compare with the 獲勝者 side; a 1–0 or 2–1 result is needed (so far only 3–0 and one 2–0). |
| M3 | "gold ours/theirs" is a pixel count | already proven by the table in §3 (same frame 1 s apart gives 12128 → 27973). To close it: replace `crowns()` gold fallback with crown-glyph counting and confirm the campaign rows stop reporting "wins" on draft screens. |
| M4 | reward pick: gold 375 vs chest, and the 30 s deadline | 20 completed matches, log the box chosen, the gift-box number and the 獎勵 value on the result and on the next result; compare per choice. Also log the value shown when the box is gold (is it always 375?). |
| M5 | token is paid for completing vs for the pick | run one match to completion, lock a pick, read the gift number on the next result or the lobby gift box before/after; run a second, lock nothing, confirm 0. |
| M6 | round-1 pick becomes the round-4 legendary | 10 matches: pick a known card in round 1, OCR round 4's draft and confirm that card's name and the merged effect appear. |
| M7 | skip → next draft gives both | already measured 21/78 exits with `兩個隨機事件都是你的！`. To close: count skips in a match and confirm the double draft appears exactly once, and that the skip is unavailable afterwards (`最多可跳過1次`). |
| M8 | draft timer at 0 auto-picks the top option (or auto-skips) | 10 event drafts left alone; record which option would have applied by checking the deck's modifiers / the next round header for the legendary card. |
| M9 | `請先選擇卡牌` fallback deck is random | 10 card drafts left alone, OCR the dealt cards at the first battle frame; compare the dealt sets across matches; confirm the dealt deck is not the account deck. |
| M10 | event effects change outcomes | A/B 20 matches each: pick-on-deck vs always-skip. Primary: crowns differential; secondary: the result's 獎勵 value; control: same drafted deck family. |
| M11 | what ends a match early | log `對戰結束！` with the 剩餘時間 value; 10 occurrences should all show a King Tower at 0 (or a 3-crown row), none should show it on a princess-tower kill. |
| O1 | lobby entry is 每日額外獎勵 | one lobby frame OCR'd; if the tile is not there, find which element opened matchmaking in the 12-13 session (mode switcher arrows around 對戰 are the suspect). |
| O2 | `獎勵` two boxes are a choice, not a display | tap left box vs right box on separate matches and read which icon is highlighted before 確定. |
| O3 | reward timer is fresh 30 s each match | count from first result frame to `時間到` across 5 matches (0118→0128 gave 29 s). |

---

## 6. Notes for the code (observations, not changes)

* `meta.screen_state` classifies `時間到` as `result`; that string is now specifically an *expired reward pick*, so
  such a screen should be read as a failed claim, not as a match verdict.
* `meta.campaign_stage()` searches `第N關 / 關卡N / STAGE N / 第N階段`. The screen prints **`離混沌試煉N開始還有`** —
  none of those patterns will ever match. Stage = `(N − 1)` of the trial in progress.
* `meta.choose_event*` compares against `cards.DECK` (the account's ladder deck). In this mode the relevant deck is
  the 8 cards drafted this match; an event naming 火球 while the drafted deck has no Fireball is a skip.
* `Runner.read_result`'s `gold-fallback` verdict produced two false "wins" in campaign logs; the fallback should be
  disabled when the frame is not a result screen.
* The bot's `dismiss()` taps `確定` on the result screen without selecting a reward box — that is the expiry path
  in §4 P0.

---

## 7. Open questions

* Does a 0 s draft auto-pick the top option, or skip? (M8)
* Is the legendary upgrade strictly the round-1 card, and is round 4 always that card? (M6)
* Can the opponent be a bot? Names vary (edgar, JOHN, LEO, Alex_11); the 3–0 losses at 1:52 suggest a
  real opponent. Nothing in the evidence decides it.
* Does a match that reaches 3:00 without a King Tower fall go to overtime (the ladder result frames show `加時賽`),
  or straight to 獲勝者 by crowns? Not observed for campaign.
