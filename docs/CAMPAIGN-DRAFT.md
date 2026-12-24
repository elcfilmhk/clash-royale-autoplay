# 選擇您卡牌 — does the pre-battle card draft complete? (measured 2026-12-15)

**Verdict:** yes, in the campaign it completes. A draft is **4 picks, not 8** (modal 4 taps, 20/31 drafts).
The bot leaves `選擇您卡牌` after the 4th tap and enters the event draft with a picked deck. `請先選擇卡牌`
appears **0 times** in every 2026-12-15 campaign log. The 26 s clock is never the constraint: 4 taps at
~1.5 s = ~6 s of a ~25 s budget. The `deck read from the hand (4)` line is the **hand reader** seeing the
4 hand slots (+1 next card), not a half-filled draft — the same deck grows to 8 as cards cycle.

Evidence: `/tmp/camp/0010-0018.png` + `camp_ocr.json`; `~/.hermes/cra/daily/2026-12-15-campaign-run*.out`
(31 card-draft episodes, 146 tap lines, all runs with drafts: 8–13, 15, 17–21); `runs/camp_deck_0..5.png`.

## 1. Frames 0010–0018 — what the draft screen actually shows

| frame | OCR marker | timer | offered pair | slots |
|---|---|---|---|---|
| 0010 | `選擇您卡牌`, `4`, `6`, `離對戰開始還有：` | 25秒 | left cost 4, right cost 6 | 2 rows of 8 slots (yours + opponent), all 16 empty |
| 0011 | same | 22秒 | same pair | empty |
| 0012 | same | 19秒 | same pair | empty |
| 0013 | same | 16秒 | same pair | empty |
| 0014 | same | 13秒 | same pair | empty |
| 0015 | same | 10秒 | same pair | empty |
| 0016 | same | 8秒 | same pair (`4` missed by OCR) | empty |
| 0017 | same | 5秒 | same pair | empty |
| 0018 | same | 2秒 | same pair | empty |

Measured: one pair stays on screen for the whole ~23 s window (25→2 s at ~2.9 s/frame); the 8 slots on
each side do **not** auto-fill and no selection highlight appears. The pair only advances on a tap, so a
static capture cannot show slot filling. Expiry sequence in the same capture: 0141 `4秒` → 0142 `1秒` →
0143–0145 header clears → 0146 `請先選擇卡牌` (y=1274) → 0147 `選擇隨機事件` (trial 2, 2:56). Only one pair is
ever visible per stage, and only one pair per screenshot.

## 2. Taps per draft and expiry in the logs

Consecutive `pre-battle card draft - tapping` lines per draft (all 15 runs that logged a draft):

* 31 drafts, 146 taps; mean **4.7** taps/draft; histogram: 3×1, **4×20**, 5×3, 6×3, 7×2, 8×2.
* 4 taps is modal (65%); no draft has fewer than 3. The two 8-tap drafts (run13, run15) are consecutive
  taps in the card band `y=799–826` and still end at the event screen; the extra taps are transition
  taps (see §4), not extra picks.
* Every draft's next non-tap line is `event - taking …` / `event - neither option … 跳過選擇`, followed
  by `deck read from the hand (4)`. The game left the card draft after ~4 taps in all 31 drafts.
* `grep -rn 請先選擇卡牌 ~/.hermes/cra/daily/` → **0 hits** (all dates). The string exists only in the
  non-bot capture (`/tmp/camp/0146.png`), where nobody tapped for 25 s.
* Tap x/y: left-card picks cluster at `(277±3, 630–649)` and `(210–251, 799–826)`; right-card picks at
  `(518, 633)`. OCR puts the elixir badges at y≈648, card-name noise at y≈800, header y≈355, timer y≈698:
  the card band is roughly y 430–830, so all those points hit the offered cards. `(350,550)` occurred once
  as the no-candidate fallback and also landed between the cards.

## 3. Hand read at battle start

`deck read from the hand (n)` across 34 reads: **2×2, 3×7, 4×25** — never 5–8 at battle start.
`deck grew to N` later in the same match reaches 5, 6, 7 and **8** (run15: 4→5→6→7→8; run21 several
matches reach 7). `_learn_campaign_deck()` samples 6 frames of the 4-slot hand while the elixir bar
unreadable flag is still settling; `_campaign_probe_deck()` unions names as cards cycle into the hand.
So 4 at t=0 is expected for any 8-card deck, drafted or fallback, and is **not** evidence of a failed draft.
(A fallback deck would also have 8 cards; the proof of completion is §2, not the hand size.)

## 4. What the bot should do (code sketch; not applied)

The current flow is nearly right but conflates "tap once" with "answer the draft", and `screen_state()`
maps the expiry text `請先選擇卡牌` to `card_choice` too, so on expiry `card_choice_target()` can return a
blind point and keep tapping. Changes:

1. **Loop until the header disappears**, not a fixed tap count; expect ~4 picks, cap at 8, budget 24 s.
2. **Wait for the pair to change (~1.2 s)** after each tap before re-tapping — removes the 5–8 tap runs
   (re-tapping a stale frame while the screen transitions; harmless but it burns clock and could pick a
   second pair's left card).
3. **Treat `請先選擇卡牌` as expired, never as an offer**: log it, stop tapping, wait for the event/battle.
4. Keep the deterministic left-card policy and log `picks` + elapsed time so the drafted deck is attributable.

```python
# autoplay/meta.py — separate the expiry state; never offer a tap target for it
def screen_state(texts):
    joined = " ".join(texts)
    ...
    if "選擇您卡牌" in joined:            # offer screen only
        return "card_choice"
    if "請先選擇卡牌" in joined:
        return "card_expired"            # fallback deck; nothing to tap
    ...
# autoplay/runner.py — replace the state == "card_choice" block in _campaign_wait_battle
CARD_LEFT_CENTRE, CARD_RIGHT_CENTRE = (280, 560), (520, 560)
def _card_draft(self, toks, budget_s=24.0):
    """Answer the 選擇您卡牌 draft until the header leaves. Measured: 4 picks, ~25 s clock."""
    t0, picks = time.time(), 0
    while time.time() - t0 < budget_s:
        texts = [t["text"] for t in toks]
        if not any("選擇您卡牌" in x for x in texts):
            print(f"  [campaign] card draft done: picks={picks} in {time.time()-t0:.1f}s")
            return picks
        if "請先選擇卡牌" in " ".join(texts):
            print(f"  [campaign] card draft EXPIRED after {picks} picks (fallback deck)")
            return picks
        pt = meta_mod.card_choice_target(toks) or CARD_LEFT_CENTRE
        pt = (min(max(pt[0], 200), 600), min(max(pt[1], 520), 660))   # stay on the card band
        self._campaign_tap(pt, wait=0.35)
        picks += 1
        t_tap = time.time()
        while time.time() - t_tap < 1.2:                # wait for the offered pair to change
            img = self.snap("runs/campaign_screen.png")
            toks = self._ocr_cache.tokens(img, lambda: ocr("runs/campaign_screen.png"))
            if not any("選擇您卡牌" in t["text"] for t in toks):
                print(f"  [campaign] card draft done: picks={picks} in {time.time()-t0:.1f}s")
                return picks
    print(f"  [campaign] card draft still open after {budget_s:.0f}s, picks={picks}")
    return picks
# then in _campaign_wait_battle:
if state in ("card_choice", "card_expired"):
    self._card_draft(toks)
    n += 1
    continue
```

Also in `_handle_event_screen()`'s `card_choice` branch, drop the `or (350, 550)` fallback for this
state (tap only when `card_choice_target()` returns a hit, otherwise return False), and count the
drafted cards from the `deck read from the hand` + `deck grew to` union for the event chooser.

**Budget check.** 4 picks × (0.35 s tap + ≤1.2 s wait) ≈ 6.2 s worst case, inside the 25 s shown in
0010 and the 26–28 s observed in 0073/0134. Even 8 taps at 1.5 s = 12 s fits; the only way to lose the
draft is to stop tapping while `選擇您卡牌` is still on screen.
