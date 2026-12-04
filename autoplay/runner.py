"""Match runner: lobby -> battle -> play -> result -> repeat, with win/loss detection."""
import io
import json
import os
import subprocess
import time

import numpy as np
from PIL import Image
import uiautomator2 as u2

from . import engine, strategy as strat_mod
from .senses import Senses, SLOTS
from .fasttouch import FastChannel, line
from .nav import ocr, find

SERIAL = "R83W90N98RB"
RESULT_LOG = "runs/results.jsonl"


def verbose_unknown(st):
    """Print why a frame was not treated as a battle (debugging aid; kept cheap)."""
    print(f"    [not-battle] elixir={st.get('elixir')} hand_conf="
          f"{[round(h.get('conf', 0), 2) for h in (st.get('hand') or [])]}")
    return False


class Runner:
    DISMISS = ("確定", "繼續", "領取", "收集", "下一步", "關閉", "稍後", "OK")

    def __init__(self, version="v3", serial=SERIAL):
        self.strategy = strat_mod.get(version)
        self.d = u2.connect(serial)
        self.ch = FastChannel(serial)
        self.ch.connect()
        self.sen = Senses(deck_png=os.path.join(os.path.dirname(__file__), "deck1.png"))
        self.deploys = 0
        self.defends = 0

    # --- io -----------------------------------------------------------------
    def snap(self, path=None, tries=4):
        """One frame. `adb exec-out screencap` occasionally returns a truncated PNG (USB hiccup), which used to
        kill the whole series with UnidentifiedImageError - retry before giving up."""
        last = None
        for i in range(tries):
            png = subprocess.run(["adb", "-s", SERIAL, "exec-out", "screencap", "-p"],
                                 capture_output=True, timeout=90).stdout
            try:
                img = np.array(Image.open(io.BytesIO(png)).convert("RGB"))
                if path:
                    Image.fromarray(img).save(path)
                return img
            except Exception as e:                 # truncated / empty PNG
                last = e
                time.sleep(0.6 + 0.4 * i)
                subprocess.run(["adb", "-s", SERIAL, "shell", "true"], capture_output=True)
        raise RuntimeError(f"screencap failed {tries}x: {last}")

    def tap_label(self, *needles):
        self.snap("/tmp/nav.png")
        pos = find(ocr("/tmp/nav.png"), *needles)
        if pos:
            self.d.click(*pos)
            return True
        return False

    # --- result detection ---------------------------------------------------
    def crowns(self, img):
        a = img.astype(int)
        R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
        gold = (R > 195) & (G > 140) & (B < 110) & (R - B > 90)
        return int(gold[170:360].sum()), int(gold[540:730].sum())   # (top=them, bottom=us)

    def read_result(self):
        img = self.snap()
        path = "/tmp/nav.png"
        Image.fromarray(img).save(path)
        lines = ocr(path)
        toks = [t["text"] for t in lines]
        joined = " ".join(toks)
        # The end screen differs by locale and by win/loss: accept any of the markers a result screen can
        # carry, otherwise a win can be missed and the series silently restarts.
        RESULT_MARKERS = ("確定", "獲勝者", "勝利", "失敗", "再來一局", "平局", "繼續")
        if not any(m in joined for m in RESULT_MARKERS):
            return None, img

        # Primary: where the 獲勝者 banner sits. Bottom half = our side, top half = theirs.
        banner_y = None
        for t in lines:
            if "獲勝者" in t["text"]:
                banner_y = int((t["y0"] + t["y1"]) / 2)
                break
        gold_top, gold_bottom = self.crowns(img)

        if banner_y is not None:
            verdict = "win" if banner_y > 500 else "loss"
            basis = f"banner_y={banner_y}"
        else:
            verdict = "win" if gold_bottom > gold_top else "loss"
            basis = "gold-fallback"

        # Trophy delta: only an exact signed integer token (a bare "+3" elsewhere on screen — gold, gems —
        # was being read as a trophy change).
        plus = next((t["text"].strip() for t in lines
                     if t["text"].strip()[:1] in "+-" and t["text"].strip()[1:].isdigit()), None)
        return {"verdict": verdict, "basis": basis, "gold_top": gold_top,
                "gold_bottom": gold_bottom, "trophy_delta": plus, "tokens": toks[:10]}, img

    # --- navigation ---------------------------------------------------------
    def dismiss(self):
        """Tap whatever confirm/collect button the current screen has."""
        self.snap("/tmp/nav.png")
        lines = ocr("/tmp/nav.png")
        best = None
        for t in lines:
            txt = t["text"].replace(" ", "")
            for d in self.DISMISS:
                if d in txt:
                    y = int((t["y0"] + t["y1"]) / 2)
                    x = int((t["x0"] + t["x1"]) / 2)
                    if best is None or y > best[1]:
                        best = (x, y)
                    break
        if best:
            self.d.click(best[0], best[1])
            time.sleep(2.0)
            return True
        self.d.click(400, 1290)
        time.sleep(1.6)
        return False

    def _in_battle(self, st):
        """A real battle frame: elixir readable AND most hand slots identified.

        The result screen also shows pink near the elixir row and a card-like footer, so `elixir is not
        None` alone returned "battle" on the post-match screen; play_match then exited after one frame
        ("match over after 1s") and the series never re-queued.
        """
        if st.get("elixir") is None:
            return False
        conf = [h.get("conf", 0) for h in (st.get("hand") or [])]
        return sum(1 for c in conf if c and c >= 0.5) >= 1      # one recognisable card is enough

    def ensure_lobby(self, tries=14):
        for _ in range(tries):
            img = self.snap()
            st = self.sen.read(img)
            if self._in_battle(st):
                if self._in_battle(self.sen.read(self.snap())):
                    return "battle"
                continue
            res, _ = self.read_result()
            if res:
                self.dismiss()
                continue
            if self.tap_label("對戰", "戰鬥"):
                time.sleep(3.0)
                continue
            if verbose_unknown(st):
                pass
            if self.tap_label(*self.DISMISS):
                time.sleep(1.8)
                continue
            self.d.click(400, 1290)
            time.sleep(1.6)
        return "unknown"

    # --- play ---------------------------------------------------------------
    def _probe_deploy(self, card, target, wait=0.30, before=None, elixir_before=None):
        """Did the card actually land where we aimed? Measures the gesture, not the intention.

        The user's report was "you cannot drop cards correctly", and nothing in the log could confirm or
        refute it: the log prints the target we asked for, never where the unit appeared. This grabs a frame
        shortly after the drag and reports the distance from the aimed cell to the nearest detected unit.
        """
        try:
            time.sleep(wait)
            st = self.sen.read(self.snap())
            tx, ty = target
            if elixir_before is not None and st.get("elixir") is not None:
                dropped = elixir_before - st["elixir"]
                flag = "PLAYED" if dropped >= card["cost"] - 0.9 else "NOT PLAYED (elixir unchanged)"
                print(f"    [probe] {card['name']} cost {card['cost']}: elixir "
                      f"{elixir_before:.1f} -> {st['elixir']:.1f}  => {flag}")
            after = (st.get("all_units") or []) + (st.get("enemy_units") or [])
            before = before if before is not None else getattr(self, "_pre_units", [])
            # only units that were NOT on screen before the gesture count as "the card we just played"
            cands = [u for u in after
                     if not any(abs(u["x"] - b["x"]) < 45 and abs(u["y"] - b["y"]) < 45 for b in before)]
            if not cands:
                cands = after
            if not cands:
                print(f"    [probe] {card['name']} -> ({tx},{ty}): no unit detected after deploy")
                return
            best = min(cands, key=lambda u: (u["x"] - tx) ** 2 + (u["y"] - ty) ** 2)
            d = ((best["x"] - tx) ** 2 + (best["y"] - ty) ** 2) ** 0.5
            print(f"    [probe] {card['name']} aimed ({tx},{ty}) nearest unit "
                  f"({int(best['x'])},{int(best['y'])}) off by {d:.0f}px = {d/41.875:.1f} tiles")
        except Exception as e:
            print(f"    [probe] failed: {e}")

    def deploy(self, card, target):
        """Play a card. Two modes, because a drag is not the only way and may not be the reliable one.

        tap  (default): tap the card to select, tap the field to place. Two discrete events, no velocity, no
             path - if a drag ends a few pixels off the game still places exactly where the second tap lands.
        drag: the original press-move-release gesture (CRA_DEPLOY=drag).
        """
        if os.environ.get("CRA_DEPLOY", "tap") == "tap":
            sx, sy = card.get("x", SLOTS[card["slot"] - 1][0]), card.get("y", SLOTS[card["slot"] - 1][1])
            want = card["cost"]
            for attempt in range(3):
                try:
                    # select the card, give the game time to raise it, then place it
                    self.ch.touch(0, sx, sy); time.sleep(0.05); self.ch.touch(1, sx, sy)
                    time.sleep(0.28)
                    self.ch.touch(0, target[0], target[1]); time.sleep(0.06)
                    self.ch.touch(1, target[0], target[1])
                except Exception:
                    self.ch.close(); time.sleep(0.4); self.ch.connect()
                    continue
                # Verify with the HAND, not the elixir bar: a played card leaves the hand and the next card
                # takes its place, which is a discrete, unambiguous signal. The elixir bar lags by hundreds of
                # ms and refreshes fast, so "delta < cost" cannot tell a missed tap from a slow animation - and
                # retrying on that signal double-deployed cards (measured: a 3-cost play reading as a 3.9 drop).
                time.sleep(0.6)
                try:
                    after = self.sen.read(self.snap())
                except Exception:
                    after = None
                still_there = False
                if after and after.get("hand"):
                    h = [x for x in after["hand"] if x.get("slot") == card["slot"]]
                    still_there = bool(h) and h[0].get("name") == card["name"]
                if os.environ.get("CRA_PROBE") == "1":
                    print(f"    [deploy] {card['name']} slot {card['slot']} @x={card.get('x')} "
                          f"conf={card.get('conf')}: "
                          f"{'NOT PLAYED (card still in hand)' if still_there else 'played (hand advanced)'}")
                    self._probe_deploy(card, target, elixir_before=self._pre_elixir)
                return not still_there
            return False
        sx, sy = card.get("x", SLOTS[card["slot"] - 1][0]), card.get("y", SLOTS[card["slot"] - 1][1])
        pts = line(sx, sy, target[0], target[1], 18)
        for _ in range(2):
            try:
                self.ch.touch(0, *pts[0]); time.sleep(0.12)
                for p in pts[1:]:
                    self.ch.touch(2, *p); time.sleep(0.008)
                time.sleep(0.12)
                self.ch.touch(1, *pts[-1])
                if os.environ.get("CRA_PROBE") == "1":
                    self._probe_deploy(card, target, elixir_before=self._pre_elixir)
                return True
            except Exception:
                self.ch.close(); time.sleep(0.4); self.ch.connect()
        return False

    def play_match(self, max_s=200, verbose=True):
        """One screencap per decision.

        The old loop took a frame to decide, then two more (before/after) to measure the elixir the
        deploy spent, and slept 1.4-1.6 s per iteration. `adb exec-out screencap` costs ~1.0 s, so a
        decision cost 5-6 s: measured 12 deploys in a 175 s match, with elixir sitting at the cap and
        leaking. Speed matters more than the spent= telemetry: decide from one frame, deploy, short
        pause, and infer spend from the next frame.
        """
        t0 = time.time()
        log = []
        spends = []
        miss = 0
        search_off = False          # set when a searched cell has twice failed to actually deploy
        _no_spend = 0
        _last_elixir = None
        while time.time() - t0 < max_s:
            st = self.sen.read(self.snap())
            if st["elixir"] is None:
                # A single unreadable frame is not the end of a match: a deploy animation, a troop covering
                # the bar or a transient overlay all hide the elixir row. Declaring the match over on the
                # first miss ended three v6.5 matches after 14-20 s with 4-5 deploys.
                miss += 1
                if miss < 4:
                    time.sleep(0.4)
                    continue
                if verbose:
                    print(f"  match over after {time.time()-t0:.0f}s ({miss} unreadable frames)")
                    # Diagnostic: what was actually on screen when the loop gave up?
                    try:
                        import datetime
                        p = f"runs/miss-{datetime.datetime.now():%H%M%S}.jpg"
                        self.snap(p)
                        toks = [t["text"] for t in ocr(p)][:12]
                        print(f"    screen at exit: {p} tokens={toks}")
                    except Exception as e:
                        print(f"    screen capture failed: {e}")
                break
            miss = 0
            act = engine.decide(st, self.strategy)
            if act and search_off:
                act["reason"] += " [cell:rules]"
            if act and not search_off and (getattr(self.strategy, "search_cells", False) or os.environ.get("CRA_SEARCH_CELLS") == "1"):
                # rules pick the card; the simulator picks the cell (see autoplay/cell_planner.py)
                try:
                    from . import cell_planner
                    # refine() already returns SCREEN pixels; scaling them again sent the touch to
                    # (8800, 35154) and every deploy landed in the clamped corner (v6.8: 1W/9L before this).
                    px, py = cell_planner.refine(st, 0, act["card"]["name"], act["target"])
                    act["target"] = (int(px), int(py))
                    act["reason"] += " [cell:search]"
                except Exception:
                    pass
            if act:
                before = st["elixir"]
                # A deploy whose touch misses still logs a decision, and elixir then never drops — the
                # (8800,35154) run redeployed Valkyrie 17 times at 10.0 elixir. Two no-spend deploys in a row
                # mean the searched cell is not reaching the game: drop back to the rule's cells.
                _search_on = (getattr(self.strategy, "search_cells", False)
                              or os.environ.get("CRA_SEARCH_CELLS") == "1")
                if _search_on and _last_elixir is not None and not search_off:
                    if before >= _last_elixir - 0.3:
                        _no_spend += 1
                        if _no_spend >= 2:
                            search_off = True
                            print("    [cell:search disabled] two deploys in a row spent no elixir")
                    else:
                        _no_spend = 0
                _last_elixir = before
                self._pre_units = st.get("all_units") or []
                self._pre_elixir = st.get("elixir")
                self.deploy(act["card"], act["target"])
                self.deploys += 1
                if act["reason"].startswith("DEFEND"):
                    self.defends += 1
                msg = (f"t={time.time()-t0:5.1f}s {act['reason']} -> {act['card']['name']} "
                       f"({act['card']['cost']}) @{act['target']} elixir_before={before}")
                if verbose:
                    print(msg)
                log.append(msg)
                spends.append(before)
                time.sleep(0.25)
            else:
                time.sleep(0.25)
        if spends and verbose:
            print(f"  deploys/min: {len(spends) / ((time.time()-t0)/60):.1f}")
        return log

    def _record_start(self, tag):
        """screenrecord the match (180 s per file, chained) so a loss can be reviewed instead of guessed at."""
        self._rec = []
        try:
            self._rec_n = 1
            self._rec_files = []
            self._rec_proc = subprocess.Popen(
                ["adb", "-s", SERIAL, "shell", "screenrecord", "--time-limit", "180",
                 "--bit-rate", "2500000", f"/sdcard/rec_{tag}_{self._rec_n}.mp4"])
        except Exception as e:
            print(f"  recording unavailable: {e}")
            self._rec_proc = None

    def _record_stop(self, tag):
        if not getattr(self, "_rec_proc", None):
            return []
        try:
            self._rec_proc.wait(timeout=190)
        except Exception:
            subprocess.run(["adb", "-s", SERIAL, "shell", "pkill", "-INT", "screenrecord"], capture_output=True)
            time.sleep(1.5)
        out = []
        os.makedirs("runs/videos", exist_ok=True)
        for n in range(1, getattr(self, "_rec_n", 1) + 1):
            remote = f"/sdcard/rec_{tag}_{n}.mp4"
            local = f"runs/videos/{tag}_{n}.mp4"
            r = subprocess.run(["adb", "-s", SERIAL, "pull", remote, local], capture_output=True, text=True)
            if os.path.exists(local) and os.path.getsize(local) > 100000:
                out.append(local)
            subprocess.run(["adb", "-s", SERIAL, "shell", "rm", "-f", remote], capture_output=True)
        if out:
            print(f"  recorded: {', '.join(out)}")
        return out

    def run_once(self, max_s=200, verbose=True):
        if self.ensure_lobby() != "battle":
            print("  could not start a battle")
            return None
        tag = time.strftime("%H%M%S")
        recording = os.environ.get("CRA_RECORD") == "1"
        if recording:
            self._record_start(tag)
        log = self.play_match(max_s, verbose)
        videos = self._record_stop(tag) if recording else []
        for _ in range(12):
            time.sleep(2.5)
            res, img = self.read_result()
            if res:
                res["strategy"] = self.strategy.version
                res["deploys"] = self.deploys
                res["defends"] = self.defends
                res["log"] = log
                if videos:
                    res["videos"] = videos
                return res
        return None

    def run_series(self, n=3, max_s=200, max_matches=None):
        results = []
        streak = 0
        for _ in range(max_matches or n * 2):
            print(f"\n=== match {len(results)+1} (strategy v{self.strategy.version}) ===")
            res = self.run_once(max_s)
            if not res:
                print("  no result detected; retrying")
                continue
            results.append(res)
            streak = streak + 1 if res["verdict"] == "win" else 0
            print(f"  RESULT: {res['verdict']}  ({res.get('basis')}, trophy {res.get('trophy_delta')})"
                  f"  deploys={res['deploys']} defends={res['defends']}  streak={streak}")
            _append_jsonl(RESULT_LOG, {k: v for k, v in res.items() if k != "log"})
            self.deploys = self.defends = 0
            if streak >= n:
                print(f"\n*** {n} consecutive wins ***")
                break
        return results


def _append_jsonl(path, obj):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")
