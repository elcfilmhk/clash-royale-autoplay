# 混沌試煉 — are the tower counts readable?

Scope: is the tower state fed from `senses.py` / `tower_timeline.py` into the runner valid in campaign mode, and
what should replace it. Numbers are from 150 frames `/tmp/camp/0001–0150.png` (11:45–11:52) and the 2026-12-15
campaign logs; nothing was run on the device. Boxes re-OCR'd into `/tmp/twocrops/camp_ocr_x.json` (`autoplay/nav.py:11`).

**Verdict.** The HP-bar tower count is unusable in this mode and a clamp cannot repair it: on verified
live-battle frames it is correct for the enemy in **20/44** frames (45%) and for us in **12/44** (27%), and
never over-counts (0/44). The impossible values in the logs come from screens that are not the arena — a
loading/tip splash yields 2–4 "enemy towers", the deck draft yields 1–2. There is **no crown counter on the
battle HUD**; the red/blue crown scoreboard exists only once `對戰結束！` is on screen and the local OCR
cannot read its 46×34 px digits. What *is* readable is the HP number above each tower: presence finds both
enemy towers in **42/44** live frames and cannot exceed 2 by construction.

## 1. What the logs show

`[sense]` (every 30 frames, runner.py:1159-1160) over the 21 files `~/.hermes/cra/daily/2026-12-15-campaign-run*.out`:
**118 lines, 20 impossible (17.0%)**, in 7 files — run 1/1, run3 1/1, run9 2/4, run13 4/16, run15 5/18,
run19 3/8, run21 4/26 (impossible / lines); the other 14 files have none. `theirs` 0:39, 1:22, 2:37, 3:12, 4:7,
5:1. `ours` 0:54, 1:49, 2:15 — never >2.

`[towers]` timeline (tower_timeline.py:14, DEBOUNCE=5): **98 confirmed events, 16 of them `TOOK a tower` with
the count starting >2** (theirs 5→0 ×5, 3→0 ×9, 3→2 ×2; e.g. run21:27-31 prints five `theirs 5->0` at t=42.3 s
for one debounced 5-tower drop). 40 of 98 events end at 0: most events are a count collapsing to zero.

`[towers] start` (runner.py:1161-1163) ×39: (2,0)×7, (2,1)×8, (2,2)×7, (2,3)×4, (2,4)×1, (2,5)×1, (2,6)×1,
(1,1)×2, (1,2)×3, (1,3)×1, (1,4)×1, (0,0)×3 — 9 of 39 impossible. `campcap.out` (the log of this 11:45
session) has 3 `[sense]` lines, `theirs` max 2; every impossible reading is from the 12:25–15:58 runs, whose
frames were not captured.

## 2. What each screen reads

Each frame classified by UI text + elixir bar, then run through unmodified `classify_towers(raw, bar_full=83)`:

| screen | n | (ours, theirs) |
|---|---|---|
| live battle (elixir bar at y=1312) | 44 | (1,0)×5 (1,1)×8 (1,2)×19 (2,0)×5 (2,1)×6 (2,2)×1 |
| card draft `選擇您卡牌` | 28 | (0,1)×18 (0,2)×10 |
| result `獲勝者`/`獎勵` | 25 | (0,0)×21 (0,1)×3 (0,2)×1 |
| event draft / search / lobby | 31 | (0,0)×31 |
| **loading/tip splash** | **4** | (0,2)×2 (0,3)×1 **(0,4)×1** |
| arena-intro + other | 25 | ≤2 everywhere |

* Live battle: enemy 2/2 in **20/44 (45%)**, 1 in 14, 0 in 10; ours 2/2 in **12/44 (27%)**, 1 in 32.
  **No live frame gives >2 on either side.**
* Only the splash gives >2: `0004.png` (`部落衝突：皇室戰爭 你知道嗎… 97%`) → 4, `0070.png` → 3, `0091/0092` → 2.
  run21's 5 is not reproducible here; proven is that the number follows the screen, not the board. The deck
  draft reads 1–2 "enemy towers" on all 28 frames (card art behind the overlay).

## 3. Why the bar path fails (two defects, not the band)

Live campaign geometry matches ladder: enemy bars **y≈201 w 79-80** at x≈213/608, ours **y≈837 w 83** at
x≈215/610. The bands in `classify_towers` (senses.py:33: enemy 0–220, ours 815–875) are not the bug. The
campaign HUD draws the HP number *over* the bar:

1. **Number touches the bar → component too tall → dropped.** `_bars` keeps `3<=h<=18` (senses.py:108).
   Frame 0026: comps `x205-349 y182-221 w144 h39` and `x446-607 y196-223 w161 h27` (bar+crown+digits fused)
   → both rejected. Same match, frame 0040: `x174-253 y196-208 w79 h12`, `x569-648 y194-208 w79 h14` → both
   found. That is the frame-to-frame flicker in `theirs` (0/1/2).
2. **Number splits the bar → a fragment looks like a wounded tower.** Frames 0093–0115: left enemy bar reads
   `(214,186,29)` — a 29 px strip between digits — passes `min_w=25`, counts as one tower while the right
   tower is fused (defect 1) → `theirs=1` for 20+ frames.
3. **No screen gate** (see §2): runner.py:1159-1160 feeds whatever screen was up; the timeline debounces it.
4. **`start` is per trial, not per battle.** `self._tw = None` at runner.py:1102 is re-created at :1161; in
   campaign a `選擇隨機事件` draft cuts the 44 s trial inside the 3:00 battle (runner.py:1276-1291) and when
   the draft is unhandled the loop exits (`match over after 46s`, runner.py:1308; campcap.out:23), so the next
   trial starts a fresh baseline mid-battle.
5. **The "2" at start is not an artefact**: two princess towers per side is true at battle start. The pre-battle
   frame 0086 (six towers at 6104, no HUD, elixir None) reads (2,0), and so does the first live frame 0026 — our
   clean bars (215,838,83),(610,837,83), enemy bars fused. `ours=2` is right, `theirs=0` is defect 1; the
   impossible starts are the 3–6 ones.

## 4. Is there a crown / tower counter OCR can read?

* **Mid-battle: no crown counter.** Top-bar OCR over the 44 live frames returns only names, `無部落`, `剩餘時間`
  + `2:xx`, `0:44`; the right edge (x≥720, y 540-750) is arena art in 0026/0093. The only crowns before the end
  are the three of the `敵方` banner, shown at 3 crowns (match over, 0056).
* **Result screen: a crown scoreboard, not OCR-readable.** 0056/0116/0117, right edge x≈750-800: red digit box
  **y 562-600**, red crown 598-635, blue crown 653-680, blue digit box **y 686-726**. 0056 = red 3 / blue 0
  (3–0 for the enemy), 0117 shows `對戰結束！`. The boxes are 46×34 px: `vision_ocr` returns **0 lines** on the
  100×230 crop ×3 and on a 5× binarised mask of either box. Needs a hand-built digit template, and exists only
  post-match.
* **Tower HP numbers are readable.** Bands: enemy y0 170-218, x 141-235 / 538-629; ours y0 818-863, x 140-258
  / 536-629. Over the 44 live frames **enemy 2 numbers in 42/44 (95.5%)**, 1 in 2; **ours 2 in 15, 1 in 27,
  0 in 2** (our towers really die: `LOST ... t=23.2s`, campcap.out:15). Presence is the signal; the **value is
  noisy** — `6104` OCRs as `M5104`, `7510`, `3104`, `510`, `610A` — do not parse HP from it.

## 5. Recommendation

Don't keep bar counting, don't read crowns, don't go blind:

1. **Count alive princess towers from the HP-number OCR, on live-battle frames only**, clamp to 2, keep the
   debounce. 42/44 (95.5%) vs 45% for bars, and >2 is impossible. Gate on `st["elixir"] is not None` — the
   runner already separates non-battle screens this way (`[not-battle] elixir=None`, campcap.out:6-8).
2. If an OCR call per read is too costly (vision_ocr ≈0.19 s on a 0.6 s frame), **ignore towers entirely**:
   nothing in 混沌試煉 advances on towers or crowns (docs/CAMPAIGN-STRATEGY.md §0), so a wrong count only costs
   the finish-spell trigger (autoplay/engine.py:515,531). Deleting the timeline beats feeding it 45% counts.
3. Bars only as a clamped fallback: `min(2, n)` per side, discarding any read with `n > 2`.
```diff
--- a/autoplay/senses.py
+++ b/autoplay/senses.py
@@     def read(self, img):
         enemy_towers, our_towers = classify_towers(
             raw, bar_full=int(getattr(self, "tower_bar_full", 83)))
+        enemy_towers, our_towers = enemy_towers[:2], our_towers[:2]   # >2 is a phantom screen (§2)
@@
+OUR_TOWER_OCR_Y = (800, 884)       # HP-number bands, measured on /tmp/camp live frames
+ENEMY_TOWER_OCR_Y = (160, 224)
+def towers_from_ocr(lines):
+    """(ours, theirs) alive princess towers, from the HP number drawn above each tower (0056: gone when dead)."""
+    out = []
+    for lo, hi in (OUR_TOWER_OCR_Y, ENEMY_TOWER_OCR_Y):
+        cells = {("L" if l["x0"] < 400 else "R") for l in lines
+                 if lo <= l["y0"] <= hi and l["y1"] <= hi + 12 and any(c.isdigit() for c in l["text"])}
+        out.append(len(cells))            # one token per tower; value not parsed (6104 -> 5104/7510)
+    return out[0], out[1]
```

```diff
--- a/autoplay/runner.py
+++ b/autoplay/runner.py
@@         while ...:
-            _ours = len(st.get("our_towers") or [])
-            _theirs = len(st.get("enemy_towers") or [])
-            if self._tw is None:
+            _tw = None
+            if st.get("elixir") is not None:                 # live battle frame only
+                try:  _tw = towers_from_ocr(self._ocr_screen("runs/towers.png")[0])   # every Nth read
+                except Exception:
+                    _tw = min(2, len(st.get("our_towers") or [])), min(2, len(st.get("enemy_towers") or []))
+            if _tw is None:
+                pass                                          # unreadable screen: do not feed the timeline
+            elif self._tw is None:
-                self._tw = TowerTimeline(_ours, _theirs)
-                print(f"    [towers] start ours={_ours} theirs={_theirs}")
+                self._tw = TowerTimeline(*_tw)
+                print(f"    [towers] start ours={_tw[0]} theirs={_tw[1]}")
             else:
-                for _kind, _t in self._tw.update(_ours, _theirs, time.time() - t0):
+                for _kind, _t in self._tw.update(*_tw, time.time() - t0):
```

Also create `TowerTimeline` once per 3:00 battle, not per trial (runner.py:1102 fires per `run_battle`; a campaign
draft can end a trial, §3.4): the baseline reset hides real drops and invents others.

## 6. Still unverified
Run21's 5: nothing in the 11:45 corpus gives >2 except a splash, 12:25–15:58 was not captured; red spell/buildings
in y≤220 is the other candidate. And whether the HP number vanishes the frame a tower dies (seen only at match
end, 0056/0116) — confirm by OCR 2–3 s after a `LOST`/`TOOK`.
