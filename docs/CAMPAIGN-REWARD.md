# Campaign reward pick expires — why and what to change

Evidence: `/tmp/camp/0001..0150.png` + `scratch/camp_ocr.json`, saved exit frames
`runs/miss-*.jpg`, logs `~/.hermes/cra/daily/2026-12-15-campaign-run*.out`, `runs/results.jsonl`.

## 1. Does the implemented `reward_pick_target` work on real frames?

Yes on frames that OCR the amount, no on the rest — and **it never runs in production**.

Running `meta.reward_pick_target(nav.ocr(frame))` over the recorded pick frames:

| frame | screen | tokens | `reward_pick_target` | `leave_dialog_target` | `safe_claim_target` |
|---|---|---|---|---|---|
| 0057 | pick, clock 30 | 搗蛋鬼還是乖寶寶？, 30 | None (no 獎勵/對方已選擇, no amount) | None | None |
| 0058–0065 | pick / 離開 dialog | 對方已選擇…, 確定, clock 27/18 | None (no 100..5000 digit) | only when 離開 dialog | 確定 (401,1173) |
| 0119–0127 | pick (gold 375 variant) | 獎勵, 對方已選擇…, 375, 確定 | **(524,1074)** = inside right gold box | 0120/0123/0124/0127 → (244,883) 留下 | 確定 (400,1174) |
| 0128 | expired | 獎勵, 時間到，沒有禮物代幣。 | None | None | 確定 |

Box geometry measured from frame 0119 (800×1340): left chest box x 181..380, right gold box
x 418..617, both y 909..1106 → chest centre **(281,1007)**, gold centre **(517,1007)**; 確定 at (400,1174).

**Why it never fires:** `_campaign_dismiss_result` (runner.py:1610) calls
`safe_claim_target(toks)` first; `safe_claim_target` returns the centre of `確定` (it is in
`DISMISS_TOKENS`), so the method taps 確定 and `return True` — it never reaches `self.dismiss()`
(runner.py:337), the only place `reward_pick_target` is called (line 348). Confirmed: no
`result reward box` line appears in any of the 21 run logs.

**Second failure even if reached:** `reward_pick_target` requires an OCR'd number 100..5000.
Of 7 result-exit frames caught on the pick screen (run6 miss-124254, run8 miss-125454,
run13 miss-133401, run19 miss-143455, run20 miss-143912, run20 miss-145312, run21 miss-153212),
only **1 of 7** (run20 `獎勵 / X6 / 375`) OCR'd the amount; the other six read only
`對方已選擇，該你囉！` + `確定` (+ countdown 5/6/27). In those the function returns None.
The `搗蛋鬼還是乖寶寶？` variant (0057–0068, run21 miss-154115's predecessor) has no 獎勵 and no
amount at all and is also invisible to it.

## 2. Is the pick missed because of the result polling delay?

Partly, but the bigger loss happens **before** `read_result` is ever called.

- The pick clock is 30 s (0057 = 30; 0119 → 0128 shows 25 → 0).
- `play_match` only exits after 4 consecutive unreadable frames (runner.py:1299–1318). The
  `screen at exit` snapshot is taken at that moment, and in the logs it already reads:
  - run6/run8: clock **27** (3 s burnt)
  - run13 miss-133401: clock **6** (24 s burnt)
  - run21 miss-153212: clock **5** (25 s burnt)
  - 7 exits (run12 ×2, run13 ×2, run18, run20, run21) read **時間到** — the full 30 s had already run
    out while the bot was still in `play_match`, before any result handling.
- After that, run_campaign adds `time.sleep(2.0)` × polling iterations + snap/OCR
  (`read_result`), then `_campaign_dismiss_result` does another OCR. So the box is tapped, if
  ever, after an extra ~3–5 s.

So: 5 of the 7 non-expired pick exits had **3–25 s** (median 24 s) gone at exit; adding the 2 s
poll sleep and two OCR passes leaves only a few seconds, and in 7 of 17 result exits it was
already 0. `results.jsonl` records `tokens: 0` only on the three rows that read 時間到
(13:21:29, 13:52:05, 15:41:19); all campaign rows have tokens null/0 — no pick has ever been
locked. Expiry is match #2/#3/#4 within runs: run12 #2,#3; run13 #2,#4; run18 #2; run20 #4;
run21 #3 (the other result exits were `對方已離開，回合取消` in run10/11/15).

## 3. Proposed fix

1. **Act in the wait loop, not after it.** Handle the reward pick inside `play_match`'s
   end-of-match branch (before the 4-unreadable-frame break) or at the top of every
   `read_result` poll iteration, with no leading `time.sleep`: on the first frame containing
   `獎勵` / `對方已選擇` / `搗蛋鬼` (and not `時間到`), tap the box immediately, then tap 確定.
   `leave_dialog_target` must be checked first (a 確定 tap with no selection opens 離開這個回合？;
   answer 留下 then pick).
2. **Don't depend on reading the amount.** `reward_pick_target` should keep the numeric
   detection but fall back to the measured box geometry; prefer the gold box (fixed value,
   always claimable) at (517,1007), chest at (281,1007).
3. **Fix the priority bug.** `_campaign_dismiss_result` must run `leave_dialog_target` →
   `reward_pick_target` → 確定, i.e. never let `safe_claim_target` short-circuit when a reward-pick
   token is on screen. Treat a screen containing 時間到 as already lost (just tap 確定).

Sketch (not applied — live run in progress):

```python
REWARD_PICK_TOKENS = ("獎勵", "對方已選擇", "搗蛋鬼還是乖寶寶")
REWARD_BOX_GOLD = (517, 1007)
REWARD_BOX_CHEST = (281, 1007)

def reward_pick_target(toks):
    joined = " ".join(t["text"] for t in toks)
    if any(s in joined for s in ("時間到", "離開這個回合")):
        return None                      # expired or dialog: nothing to pick
    if not any(k in joined for k in REWARD_PICK_TOKENS):
        return None
    box = next((t for t in toks if t["text"].strip().isdigit()
                and 100 <= int(t["text"].strip()) <= 5000), None)
    return _center(box) if box else REWARD_BOX_GOLD   # layout fallback when 375 is unread

# runner._campaign_dismiss_result
def _campaign_dismiss_result(self, toks=None):
    if toks is None:
        toks, _ = self._ocr_screen("runs/campaign_result.png")
    stay = meta_mod.leave_dialog_target(toks)
    if stay:
        self._campaign_tap(stay, wait=0.8)
        toks, _ = self._ocr_screen("runs/campaign_result.png")
    box = meta_mod.reward_pick_target(toks)
    if box:
        self._campaign_tap(box, wait=0.6)     # pick first
        toks, _ = self._ocr_screen("runs/campaign_result.png")
    target = meta_mod.safe_claim_target(toks)  # then 確定
    if target:
        self._campaign_tap(target, wait=1.2)
        return True
    self.dismiss()
    return False
```

Also remove the `time.sleep(2.0)` before the first `read_result()` in the campaign loop
(runner.py:1714–1716) or move the pick check into `play_match` — every second before the first
tap comes straight out of the 30 s clock.
