"""Match runner: lobby -> battle -> play -> result -> repeat, with win/loss detection."""
import io
import json
import re
import os
import statistics
import subprocess
import threading
import time
from autoplay.engine import _hand_gap, _hand_gap_floor, _is_amb

def _is_low_conf(hand, elixir, strategy):
    """True when this frame's playable cards could not be told apart - the same question the gate asks.

    Extracted so it can be TESTED against the old behaviour rather than asserted from source text: with four
    cards at margin 0.05 the old sum formula reads 0.20 and calls the frame confident, while every individual
    slot is ambiguous. The metered percentage was therefore an elixir statistic and could not validate the gate.
    """
    playable = [h for h in hand or []
                if h.get("ready", True) and float(h.get("cost") or 0) <= float(elixir or 0)]
    if not playable:
        return False
    if all(_is_amb(h, strategy) for h in playable):
        return True
    return _hand_gap(playable, strategy) < _hand_gap_floor(strategy)


def _pick_trophy_delta(lines):
    """First PLAUSIBLE signed integer, skipping cup counts. Returns None when the frame has none.

    A single match cannot move the rating by more than 100 cups, so a larger token is a cup count read off the
    VS banner, not a delta. Skipping it matters: the frame ['+7481', '-29'] carries a real -29, and the earlier
    "take the first token, then null the field" version discarded the genuine delta on 6 of 10 rows.
    """
    for t in lines:
        tok = (t.get("text") or "").strip()
        if tok[:1] in "+-" and re.fullmatch(r"[0-9]+", tok[1:]) and abs(int(tok)) <= 100:
            return tok
    return None


def _build_stamp():
    """Short git SHA of the tree this process imported, so rows from different builds can never be pooled
    silently again: 168 rows of '9.4.0' already span a pre-fix and a post-fix build."""
    try:
        import subprocess
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              capture_output=True, text=True, timeout=5).stdout.strip() or "unknown"
    except Exception:
        return "unknown"

BUILD = _build_stamp()

import numpy as np
from PIL import Image
import uiautomator2 as u2

from . import engine, strategy as strat_mod
from . import meta as meta_mod
from .opponent import OpponentModel
from .tower_timeline import TowerTimeline
from .opp_tier import our_trophies_from_lines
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


# --- result-screen predicates -------------------------------------------------------------------
# Kept at module level so they can be exercised against the recorded end screens in runs/results.jsonl
# without a device attached. "確定" and "繼續" are deliberately NOT markers: they appear mid-match on tip
# bubbles, the trophy-milestone panel and chest popups, which is how matches were booked as finished at
# 48-57 s with 6-8 deploys against wins that run the full 141-174 s.
END_MARKERS = ("對戰結束", "再來一局", "再來一場", "平局", "對方已離開")
WEAK_MARKERS = ("勝利", "失敗")
BATTLE_HUD = "剩餘時間"


def is_winner_banner(tok: str) -> bool:
    """The winner banner, tolerant of the usual OCR damage.

    獲勝者 is recorded as 獲塍者 / 獲勝責 / 獲勝煮 / ご勝者 / 獲勝百 / 獲勝貴. Match those banner shapes, but
    do not accept every token containing 獲: 獲取/獲得 ("obtain") are ordinary reward-screen text.
    """
    return any(marker in tok for marker in ("獲勝", "獲塍", "ご勝"))


def is_result_screen(toks) -> bool:
    joined = " ".join(toks)
    if any(m in joined for m in END_MARKERS):
        return True
    if any(is_winner_banner(t) for t in toks):
        return True
    # 勝利/失敗 also label event banners; only trust them once the battle HUD is gone. A digit test is useless
    # here - the mid-match HUD is full of digits (timer, elixir, crowns, player tag).
    return any(m in joined for m in WEAK_MARKERS) and BATTLE_HUD not in joined



def sense_line(st, n):
    """One-line audit of what the DETECTOR saw, not what the opponent model believes.

    Every loss review this week needed this number and it did not exist: the log records the opponent MODEL
    (`[opp] units=0` in 100% of frames), which is a different subsystem, so "the bot never saw the push" could
    not be measured. enemy/threats come from the HP-bar unit detector; ours from the same list.
    """
    ours = [u for u in (st.get("all_units") or []) if u.get("side") == "ours"]
    return (f"    [sense] frames={n} enemy={len(st.get('enemy_units') or [])} "
            f"threats={len(st.get('threats') or [])} ours={len(ours)} "
            f"towers ours={len(st.get('our_towers') or [])} theirs={len(st.get('enemy_towers') or [])}")


class Runner:
    DISMISS = ("確定", "繼續", "領取", "收集", "下一步", "關閉", "稍後", "OK")

    def __init__(self, version="v3", serial=SERIAL, mode=None):
        # CRA_MODE=campaign selects the gold-objective strategy profile; ladder (default) is untouched.
        self.mode = (mode or os.environ.get("CRA_MODE") or "ladder").strip().lower()
        self.strategy = strat_mod.for_mode(version, self.mode)
        self.stage = None
        self._last_event_choice = None
        self._ocr_cache = meta_mod.TokenCache()
        self.d = u2.connect(serial)
        self.ch = FastChannel(serial)
        self.ch.connect()
        self.sen = Senses(deck_png=os.path.join(os.path.dirname(__file__), "deck1.png"))
        self.deploys = 0
        self.deploy_attempts = 0
        self.deploy_rejections = {"card_rest": 0, "slot_rest": 0, "learned_floor": 0,
                                  "slot_floor": 0, "affordability_margin": 0,
                                  "selection_failed": 0}
        self.low_conf_decisions = 0
        self._last_deploy_reject = None
        self._fails = {}          # consecutive deploy failures per card name (drives the escalating rest)
        self._name_need = {}      # per-CARD elixir floor below which the game refused a play (learned)
        self._slot_need = {}      # low-confidence fallback: card names are not trustworthy
        self._slot_rest = {}
        self.elix_gen = self.elix_spent = self.elix_leak = 0.0
        self._elix_last = None
        self._elix_t = None
        self.defends = 0
        # placement audit (CRA_PROBE=1): aim vs land, per deployed unit
        self.place_n = 0
        self.place_unseen = 0
        self.place_lane = 0
        self.place_depth = 0
        self.place_err = []
        self.place_raw = []
        # CRA_VERIFY_PLACEMENT=1: the game's own placement indicator vs the aim, in pixels
        self.ind_n = 0
        self.ind_miss = 0
        self.ind_err = []
        self.ind_before = []      # control error BEFORE the closed-loop correction
        self.ind_shift = []       # how far the finger had to move to hit the target
        # how each deploy was confirmed played (see _verify_pending)
        self.played_by = {"hand": 0, "elixir": 0, "retried": 0, "gaveup": 0, "unknown": 0, "unaffordable": 0}

    # --- io -----------------------------------------------------------------
    def snap_raw(self):
        """Frame via raw screencap: ~610 ms vs ~950 ms for PNG on this link, and no decode step.

        Raw format is an int32 width/height header followed by w*h*4 bytes of RGBA.
        """
        d = subprocess.run(["adb", "-s", SERIAL, "exec-out", "screencap"],
                           capture_output=True, timeout=90).stdout
        if len(d) < 16:
            raise RuntimeError("empty screencap")
        import struct
        w, h = struct.unpack("<II", d[:8])
        px = np.frombuffer(d[16:16 + w * h * 4], dtype=np.uint8).reshape(h, w, 4)
        frame = px[:, :, :3].copy()
        self._dump(frame)          # the main loop reads through here, so this is where a full recording comes from
        return frame

    def _dump(self, frame):
        """Record every frame the bot actually sees (CRA_DUMP=1) WITHOUT slowing the decision loop.

        Dumping only from the main loop covered ~40% of a match: a deploy costs 2-4 extra screencaps (selection
        check, placement, audit) that were never saved, so a 170 s match yielded 69 frames. Recording inside
        snap() means the recording is exactly the bot's visual input, at its full capture rate.

        Encoding a 165 KB JPEG inline was measured on 2026-12-13 in the only A/B available: a dumped block went
        8W-22L (26.7%) while the control with dumping off went 14W-16L (46.7%). The difference is not significant
        on its own (Fisher p~0.11, intervals overlap), but the mechanism is real - the save sits on the same path
        every decision reads through - and it is free to remove. Frames are now queued and written by a background
        thread, and dropped (with a count) rather than blocking when the queue is full, so the instrument can never
        change what it measures again.
        """
        if os.environ.get("CRA_DUMP") != "1" or not getattr(self, "_dump_dir", None):
            return
        q = getattr(self, "_dump_q", None)
        if q is None:
            return
        try:
            rel = time.time() - getattr(self, "_t0", time.time())
            q.put_nowait((os.path.join(self._dump_dir, f"{self._dump_n:05d}.jpg"), frame.copy(), round(rel, 2)))
            self._dump_n += 1
        except Exception:                      # queue full == we are already behind; drop, never block
            self._dump_dropped = getattr(self, "_dump_dropped", 0) + 1

    def _log_deploy(self, kind, pending, drop):
        """Machine-readable record of a CONFIRMED play: slot, card, cost, elixir delta, match-relative t.

        The hand labeller spent a day guessing which tile changed, because success was never logged - only
        `[deploy] ... no spend` failures were. With this line the played slot and its post-tap elixir drop are on
        disk, so a dataset can be built from evidence instead of inference. Written next to the frames when
        CRA_DUMP=1, otherwise under runs/deploys/ so it is still available after a normal block.
        """
        try:
            import json as _json
            rec = {"t": round(time.time() - getattr(self, "_t0", time.time()), 2),
                   "slot": pending.get("slot"), "card": pending.get("name"), "cost": pending.get("cost"),
                   "elixir_drop": None if drop is None else round(float(drop), 2), "confirmed_by": kind}
            d = getattr(self, "_dump_dir", None) or os.path.join("runs", "deploys")
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "deploys.jsonl"), "a") as f:
                f.write(_json.dumps(rec) + "\n")
        except Exception:
            pass

    def _dump_worker(self, q):
        from PIL import Image as _Im
        while True:
            item = q.get()
            if item is None:
                return
            path, arr, rel = item
            try:
                _Im.fromarray(arr).save(path, quality=70)
                # The decision log prints t= seconds; without this line a frame cannot be joined to the card the bot
                # intended to play, which is the only free label source for hand identity (name + slot + elixir drop).
                with open(os.path.join(os.path.dirname(path), "manifest.jsonl"), "a") as mf:
                    mf.write(json.dumps({"f": os.path.basename(path), "t": rel}) + "\n")
            except Exception:
                pass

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
                self._dump(img)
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

    def read_lobby_trophies(self):
        """Read our series-start rating from the lobby without tapping anything."""
        path = "/tmp/cra-lobby-trophies.png"
        try:
            self.snap(path)
            value = our_trophies_from_lines(ocr(path))
        except Exception as e:
            print(f"  [strength] lobby rating read failed: {e}")
            return None
        if value is None:
            print("  [strength] lobby rating unreadable; rows will store our_trophies=null "
                  "(strength_report can use --anchor)")
        else:
            print(f"  our trophies: {value}")
        return value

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
        if not is_result_screen(toks) and any(("乖寶寶" in x or "搗蛋鬼" in x) for x in toks):
            # The trick-or-treat popup ("搗蛋鬼還是乖寶寶？") sits on top of the result screen and hides the
            # winner banner: read_result returned None on every poll and the match result was lost (three
            # discarded matches on 12-19/12-20 ended this way). Close it with 關閉 and re-read once.
            for t in lines:
                if t["text"].strip() == "關閉":
                    _x = int((t["x0"] + t["x1"]) / 2); _y = int((t["y0"] + t["y1"]) / 2)
                    try:
                        self.ch.touch(0, _x, _y); time.sleep(0.05); self.ch.touch(1, _x, _y)
                        time.sleep(2.0)
                        img = self.snap()
                        Image.fromarray(img).save(path)
                        lines = ocr(path)
                        toks = [t["text"] for t in lines]
                        joined = " ".join(toks)
                    except Exception as e:
                        print(f"  [popup] close failed: {e}")
                    break
        if not is_result_screen(toks):
            return None, img

        # Primary: where the winner banner sits. Bottom half = our side, top half = theirs. Match the shape, not
        # the exact glyph: the banner OCRs as 獲勝者 / 獲塍者 / 獲勝責 / ご勝者 / 獲勝百 in the recorded screens.
        banner_y = None
        for t in lines:
            if is_winner_banner(t["text"]):
                banner_y = int((t["y0"] + t["y1"]) / 2)
                break
        gold_top, gold_bottom = self.crowns(img)

        if banner_y is not None:
            verdict = "win" if banner_y > 500 else "loss"
            basis = f"banner_y={banner_y}"
        else:
            verdict = "win" if gold_bottom > gold_top else "loss"
            basis = "gold-fallback"
            # The rules audit proved crowns() is a gold-pixel mask, not a score: the same static draft frame read
            # 12128 then 27973 a second apart. In campaign mode a gold-fallback verdict is therefore not a verdict.
            if getattr(self, "mode", "ladder") == "campaign":
                verdict = "unknown"

        # Trophy delta: only an exact signed integer token (a bare "+3" elsewhere on screen — gold, gems —
        # was being read as a trophy change).
        #
        # Bounded at WRITE time. The unbounded version stored `+7481` and `-2895` into results.jsonl — cup
        # counts read off the VS banner, not deltas — and those rows are permanent. A single match cannot move
        # your rating by more than 100, so anything larger is a misread and is stored as None.
        plus = _pick_trophy_delta(lines)
        return {"verdict": verdict, "basis": basis, "gold_top": gold_top,
                "gold_bottom": gold_bottom, "trophy_delta": plus, "tokens": toks[:10]}, img

    # --- navigation ---------------------------------------------------------
    def dismiss(self):
        """Tap whatever confirm/collect button the current screen has."""
        self.snap("/tmp/nav.png")
        lines = ocr("/tmp/nav.png")
        from . import meta as _meta
        # Campaign result screens need a choice BEFORE 確定: a reward box (chest vs gold 375) on a ~30 s clock, and
        # 「離開這個回合？」 which must be answered 留下 (離開 forfeits the gift token for both sides).
        _stay = _meta.leave_dialog_target(lines)
        if _stay:
            self.d.click(_stay[0], _stay[1]); time.sleep(1.6)
            self.snap("/tmp/nav.png"); lines = ocr("/tmp/nav.png")
        _box = _meta.reward_pick_target(lines)
        if _box:
            print(f"  [campaign] result reward box at {_box} - picking it before 確定")
            self.d.click(_box[0], _box[1]); time.sleep(1.2)
            self.snap("/tmp/nav.png"); lines = ocr("/tmp/nav.png")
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

    def _searching(self):
        """True if the screen is the 'searching for opponent' state."""
        try:
            self.snap("/tmp/nav.png")
            toks = [t["text"] for t in ocr("/tmp/nav.png")]
        except Exception:
            return False
        return any(("搜尋" in t) or ("尋找" in t) for t in toks)

    def ensure_lobby(self, tries=14):
        search_wait = 0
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
            # Matchmaking: the game can sit on 搜尋對手 (searching for an opponent) for a long time. Tapping
            # 對戰 again does nothing, and the old loop's blind click at (400,1290) just re-armed the search -
            # which is how a whole run produced zero deploys while the screen said 搜尋對手.
            if self._searching():
                time.sleep(4.0)
                search_wait += 1
                if search_wait >= 5:
                    self.tap_label("取消")
                    time.sleep(2.0)
                    search_wait = 0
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
        # Taps failed. Restart the game once and give the loop a second chance: an event popover (百發百中 /
        # 領取獎勵 / 關閉) is not a dialog the label taps can always clear, and on 2026-12-11 it ended a block at
        # match 21 of 50 - every later match logged "could not start a battle" and was lost to the guard.
        self._relaunch_app()
        for _ in range(6):
            img = self.snap()
            st = self.sen.read(img)
            if self._in_battle(st):
                return "battle"
            res, _ = self.read_result()
            if res:
                self.dismiss()
                time.sleep(1.5)
                continue
            if self.tap_label("對戰", "戰鬥"):
                time.sleep(3.0)
                continue
            if self.tap_label(*self.DISMISS):
                time.sleep(1.8)
                continue
            time.sleep(1.4)
        return "unknown"

    def _relaunch_app(self):
        """Force-stop and restart the game - the last resort when no tap clears the screen."""
        subprocess.run(["adb", "-s", SERIAL, "shell", "am", "force-stop", "com.supercell.clashroyale"],
                       capture_output=True)
        time.sleep(2.5)
        subprocess.run(["adb", "-s", SERIAL, "shell", "monkey", "-p", "com.supercell.clashroyale",
                        "-c", "android.intent.category.LAUNCHER", "1"], capture_output=True)
        time.sleep(22.0)

    # --- play ---------------------------------------------------------------
    def _verify_pending(self, st):
        """Did the card we tapped actually leave the hand?

        Evidence order, strongest first:
          1. the slot shows a different card          -> played, done
          2. elixir fell by the card's cost           -> played, done (name matching is unreliable at hand size)
          3. elixir readable and did NOT fall         -> genuinely not played -> one retry, at a DIFFERENT x
          4. elixir unreadable                        -> no verdict yet, do NOT retry blind

        Case 4 used to fall through to a retry, and that is the expensive bug: a retry re-taps the same slot, so if
        the first tap HAD played, the retry plays the next card in that slot and silently spends elixir twice.
        The retry also used to re-issue the identical coordinate that had just failed (x=540 retried 21 times in
        one series), so a genuine miss was retried with the gesture that already missed.
        """
        p = getattr(self, "_pending", None)
        if not p or not st.get("hand"):
            return
        h = [x for x in st["hand"] if x.get("slot") == p["slot"]]
        advanced = not h or h[0].get("name") != p["name"]
        e_now = st.get("elixir")
        cost = p.get("cost") if p.get("low_conf") else self._pending_cost.get(p["name"])
        # Elixir is checked BEFORE the name change, because the name change is the weak signal: the reader is a
        # coin flip on 9 of 12 frames, so a spurious different name was being accepted as proof of a play - and
        # that made the elixir branch unreachable in practice (0 of 553 per-match verdicts).
        if e_now is not None and cost is not None and self._pre_elixir is not None:
            drop = self._pre_elixir - e_now
            if drop >= 0.7 * cost:
                self.played_by["elixir"] += 1
                self._log_deploy("elixir", p, drop)
                if os.environ.get("CRA_PROBE") == "1":
                    print(f"    [deploy] {p['name']} slot {p['slot']}: played (elixir fell {drop:.1f} of {cost})")
                self._pending = None
                return
            if drop < 0.35 * cost and not advanced:
                pass        # elixir says it did not play; fall through to the retry path below
        if advanced:
            self.played_by["hand"] += 1
            self._log_deploy("hand", p, (self._pre_elixir - e_now) if (e_now is not None and self._pre_elixir is not None) else None)
            if os.environ.get("CRA_PROBE") == "1":
                print(f"    [deploy] {p['name']} slot {p['slot']}: played (hand advanced, elixir inconclusive)")
            self._pending = None
            return
        if e_now is None or cost is None:
            # No elixir reading: we have no evidence either way. Waiting one frame costs ~0.7 s; retrying blind
            # can cost a whole card. Drop the pending after a few looks and count it as unknown.
            p["blind"] = p.get("blind", 0) + 1
            if p["blind"] >= 3:
                self.played_by["unknown"] += 1
                print(f"    [deploy] {p['name']} slot {p['slot']}: unreadable - no verdict, not retried")
                self._pending = None
            return
        # Genuinely not played. One retry, at a different x inside the same card (the card body is +-58 px, so
        # +-18 stays well inside it), and only if the card is still affordable.
        if p["tries"] >= 1:
            print(f"    [deploy] {p['name']} slot {p['slot']}: still in hand after retry - giving up")
            self._slot_failed[p["slot"]] = True
            # Escalate the rest. Block 21 logged 31 failed deploys, 21 on ONE card ("Minions"), each wasting
            # a 2-3 s select-tap-retry cycle; a flat 4 s rest let it come straight back and fail again.
            _fails = self._fails.get(p["name"], 0) + 1
            try:
                _e = float(self._pre_elixir or 0.0)
                if _e:
                    if p.get("low_conf"):
                        self._slot_need[p["slot"]] = max(self._slot_need.get(p["slot"], 0.0), _e + 0.8)
                    else:
                        self._name_need[p["name"]] = max(self._name_need.get(p["name"], 0.0), _e + 0.8)
            except Exception:
                pass
            self._fails[p["name"]] = _fails
            rest = 4.0 if _fails == 1 else (10.0 if _fails == 2 else 20.0)
            if p.get("low_conf"):
                self._slot_rest[p["slot"]] = time.time() + rest
            else:
                self._card_rest[p["name"]] = time.time() + rest
            self.played_by["gaveup"] += 1
            self._pending = None
            return
        margin = self._open_margin()
        if e_now < cost + margin:
            self.played_by["unaffordable"] += 1
            self._pending = None
            return
        name = p["name"]
        slot = p["slot"]
        nominal_x = SLOTS[slot - 1][0]
        # +-18 px on the card tap is functionally the same tap, and the board tap was repeated at exactly the same
        # point, so a failed deploy failed again. Move both: 45 px on the card and a small jitter on the target.
        alt_x = nominal_x + (45 if p.get("x", nominal_x) <= nominal_x else -45)
        _tx, _ty = p["target"]
        _jit = 25 if p.get("tries", 0) % 2 == 0 else -25
        retry_target = (max(40, min(760, _tx + _jit)), max(400, min(1010, _ty + _jit)))
        self._pending = None
        try:
            self.ch.touch(0, alt_x, 1190); time.sleep(0.05); self.ch.touch(1, alt_x, 1190)
            time.sleep(0.20)
            self.ch.touch(0, retry_target[0], retry_target[1]); time.sleep(0.06)
            self.ch.touch(1, retry_target[0], retry_target[1])
            print(f"    [deploy] {name} slot {slot}: no spend - retry at x={alt_x} (was {nominal_x})")
            self._slot_used[slot] = time.time()
            self.played_by["retried"] += 1
            self._pending = {"slot": slot, "name": name, "target": retry_target,
                             "x": alt_x, "tries": p["tries"] + 1, "low_conf": bool(p.get("low_conf")),
                             "cost": p.get("cost")}
        except Exception:
            pass

    def _open_margin(self):
        """Affordability margin: relaxed inside the opening window (see Strategy.opening_margin)."""
        _t0b = getattr(self, "_battle_t0", None)
        el = (time.time() - _t0b) if _t0b else 0.0
        open_s = getattr(self.strategy, "opening_seconds", 0.0) or 0.0
        return getattr(self.strategy, "opening_margin", 0.15) if (open_s and el < open_s) else 0.45

    def _deploy_block_reason(self, card, elixir):
        """Return the learned rest/floor reason blocking this card before any gesture."""
        slot = card["slot"]
        now = time.time()
        if card.get("low_conf"):
            if self._slot_rest.get(slot, 0) > now:
                return "slot_rest"
            need = self._slot_need.get(slot, 0.0)
            return "slot_floor" if need and elixir is not None and elixir < need else None
        if self._card_rest.get(card["name"], 0) > now:
            return "card_rest"
        need = self._name_need.get(card["name"], 0.0)
        return "learned_floor" if need and elixir is not None and elixir < need else None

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

    # ---- placement audit --------------------------------------------------------------------------
    # Measures what actually happened to the card we asked for, against what the strategy asked for.
    # The old probe could not do this: it compared against a unit list captured up to a second earlier and
    # fell back to "nearest unit of any age", so a card that never spawned reported the distance to some
    # unrelated unit (257 px "off" was an enemy tank that had been walking for ten seconds).
    # The fix is to require a unit that is genuinely NEW after the gesture and to wait for the spawn, and to
    # report "unseen" rather than inventing a number.
    SPELLS = {"Fireball", "Arrows", "Zap", "Log"}

    def _audit_placement(self, act, before_units, elixir_before, t_deploy=None):
        """aim (what the strategy chose) vs land (where a new unit appeared), with role checks.

        The raw distance overstates the error: frames cost ~0.7 s, so a unit that was placed exactly on the
        aim has already walked 50-80 px by the time it is seen. Two consecutive looks give a velocity, and
        extrapolating that back to the gesture time recovers the spawn point - that extrapolated error is the
        number that actually describes the tap.
        """
        if os.environ.get("CRA_PROBE") != "1":
            return
        card, aim = act["card"], act["target"]
        role = (act.get("reason") or "").split()[0]
        if card["name"] in self.SPELLS:
            print(f"    [place] {card['name']:<14} {role:<7} aim={tuple(aim)} spell - no unit to audit")
            return
        try:
            looks = []          # [(t, units_after_spawn_only, all_units)]
            for _ in range(3):                     # spawn takes 0.3-0.7 s; three looks also give a velocity
                time.sleep(0.22)
                # Raw bar detection, no Senses state: the audit must not feed the main loop's
                # static-suppression tracker (a real unit would start looking like scenery) and it must not
                # depend on that suppression either, or a freshly spawned unit gets filtered as "static".
                frame = self.snap()
                units = [u for u in self.sen._bars(frame)
                         if u["w"] <= 45 and u["y"] < 1080 and u.get("side") == "ours"]   # our unit bars only
                # 60 px, not 28: an enemy or friendly unit that simply WALKED 50-80 px between frames used to
                # count as "newly spawned", which is how the audit ended up reporting land points on the
                # enemy half (y=151, 280, 428) and 12-tile "errors" for cards placed at our own tower.
                fresh = [u for u in units
                         if all(((u["x"] - b["x"]) ** 2 + (u["y"] - b["y"]) ** 2) ** 0.5 > 60 for b in before_units)]
                looks.append((time.time(), fresh, units))
                # keep looking after the first sighting: a single sample cannot be corrected for walk-off, and
                # Archers/Minions arrive as three units whose centroid is the real placement
                if fresh and len(looks) >= 2:
                    break
            if not looks[-1][1]:
                self.place_unseen += 1
                print(f"    [place] {card['name']:<14} {role:<7} aim={tuple(aim)} no new unit seen (unseen)")
                return

            def _dist_to(target):
                return lambda p: ((p["x"] - target["x"]) ** 2 + (p["y"] - target["y"]) ** 2) ** 0.5

            def _dist(a, b):
                return ((a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2) ** 0.5

            # group the new units (a 3-unit card spawns a small cluster) and keep the cluster nearest the aim
            t2, fresh, all_units = looks[-1]
            groups = []
            for u in fresh:
                for g in groups:
                    if _dist(u, g[0]) < 55:
                        g.append(u)
                        break
                else:
                    groups.append([u])

            def _cx(g):
                return sum(x["x"] for x in g) / len(g), sum(x["y"] for x in g) / len(g)

            chosen = min(groups, key=lambda g: ((_cx(g)[0] - aim[0]) ** 2 + (_cx(g)[1] - aim[1]) ** 2))
            u = min(chosen, key=lambda x: (x["x"] - aim[0]) ** 2 + (x["y"] - aim[1]) ** 2)
            d = ((u["x"] - aim[0]) ** 2 + (u["y"] - aim[1]) ** 2) ** 0.5
            # Back-extrapolate the whole cluster along its own velocity to the moment the gesture was issued.
            spawn = None
            if len(looks) >= 2 and t_deploy:
                t1, _fresh1, units1 = looks[-2]
                dt = t2 - t1
                back = max(0.0, min(t2 - t_deploy, 1.5))
                if dt > 0.05:
                    corrected = []
                    for x in chosen:
                        prev = [p for p in units1 if _dist(p, x) < 45]
                        if not prev:
                            continue
                        p1 = min(prev, key=_dist_to(x))
                        vx = (x["x"] - p1["x"]) / dt
                        vy = (x["y"] - p1["y"]) / dt
                        corrected.append((x["x"] - vx * back, x["y"] - vy * back))
                    if corrected:
                        spawn = (sum(c[0] for c in corrected) / len(corrected),
                                 sum(c[1] for c in corrected) / len(corrected))
            d_spawn = None
            if spawn:
                d_spawn = ((spawn[0] - aim[0]) ** 2 + (spawn[1] - aim[1]) ** 2) ** 0.5
            lane_ok = (aim[0] < 400) == (u["x"] < 400)     # lane test on the extrapolated spawn point when we
            if spawn:                                     # have one: a unit crossing the river is not a bad tap
                lane_ok = (aim[0] < 400) == (spawn[0] < 400)
            depth_ok = abs((spawn[1] if spawn else u["y"]) - aim[1]) <= 120
            self.place_err.append(d_spawn if d_spawn is not None else d)
            self.place_raw.append(d)
            self.place_n += 1
            self.place_lane += lane_ok
            self.place_depth += depth_ok
            extra = f" spawn_err={d_spawn:.0f}px {d_spawn / 41.875:.1f}t" if d_spawn is not None else ""
            print(f"    [place] {card['name']:<14} {role:<7} aim={tuple(aim)} land=({int(u['x'])},{int(u['y'])}) "
                  f"err={d:5.1f}px {d / 41.875:4.1f}t{extra} lane={'ok' if lane_ok else 'WRONG'} "
                  f"depth={'ok' if depth_ok else 'off'}")
            # Annotate the frame the bot just saw so a recording built from the dumps shows, per deploy,
            # where it aimed and where the unit actually appeared.
            if os.environ.get("CRA_DUMP") == "1" and getattr(self, "_dump_n", 0) > 0:
                try:
                    from PIL import Image as _Im, ImageDraw as _Dr
                    p = os.path.join(self._dump_dir, f"{self._dump_n - 1:05d}.jpg")
                    im = _Im.open(p).convert("RGB")
                    dr = _Dr.Draw(im)
                    ax, ay = aim
                    dr.line([(ax - 16, ay), (ax + 16, ay)], fill=(0, 255, 0), width=3)
                    dr.line([(ax, ay - 16), (ax, ay + 16)], fill=(0, 255, 0), width=3)
                    dr.ellipse([u["x"] - 9, u["y"] - 9, u["x"] + 9, u["y"] + 9], outline=(255, 60, 60), width=3)
                    if spawn:      # blue = spawn point after removing walk-off, i.e. where the tap really landed
                        dr.ellipse([spawn[0] - 7, spawn[1] - 7, spawn[0] + 7, spawn[1] + 7],
                                   outline=(60, 160, 255), width=3)
                    _e = f"spawn {d_spawn:.0f}px" if d_spawn is not None else "no spawn est"
                    dr.text((10, 1090), f"{card['name']} raw {d:.0f}px {_e} "
                                        f"lane={'ok' if lane_ok else 'WRONG'}", fill=(255, 255, 0))
                    im.save(p, quality=72)
                except Exception:
                    pass
        except Exception as e:
            print(f"    [place] audit failed: {e}")

    def deploy_report(self):
        b = self.played_by
        # Match results count confirmed plays, not decisions. A decision can be rejected as unaffordable,
        # retried, or abandoned without spending elixir.
        self.deploys = int(b["hand"]) + int(b["elixir"])
        if not any(b.values()):
            return
        print(f"  deploys: confirmed hand={b['hand']} elixir={b['elixir']} | retried={b['retried']} "
              f"gaveup={b['gaveup']} unknown={b['unknown']} unaffordable={b['unaffordable']}")
        r = self.deploy_rejections
        print(f"  rejected: card_rest={r.get('card_rest', 0)} slot_rest={r.get('slot_rest', 0)} "
              f"learned_floor={r.get('learned_floor', 0)} slot_floor={r.get('slot_floor', 0)} "
              f"affordability_margin={r.get('affordability_margin', 0)} "
              f"selection_failed={r.get('selection_failed', 0)}")

    def elixir_report(self):
        if not self.elix_gen:
            return
        waste = 100.0 * self.elix_leak / self.elix_gen if self.elix_gen else 0.0
        unspent = 100.0 * (self.elix_gen - self.elix_spent) / self.elix_gen if self.elix_gen else 0.0
        print(f"  elixir: generated {self.elix_gen:.0f}, spent {self.elix_spent:.0f} ({100.0*self.elix_spent/max(self.elix_gen,1e-9):.0f}%), "
              f"leaked at cap {self.elix_leak:.0f} ({waste:.0f}%), unspent {unspent:.0f}%")

    def indicator_report(self):
        if not self.ind_n:
            return
        if self.ind_err:
            e = sorted(self.ind_err)
            med = e[len(e) // 2]
            within1 = sum(1 for x in e if x <= 41.875)
            b = sorted(self.ind_before)
            bef = ""
            if b and len(self.ind_before) == len(self.ind_err):
                pairs = list(zip(self.ind_before, self.ind_err))
                imp = sum(1 for x, y in pairs if y < x)
                wor = sum(1 for x, y in pairs if y > x)
                tie = len(pairs) - imp - wor
                bef = (f", before control {statistics.median(b):.1f}px "
                       f"(improved {imp}, worse {wor}, tie {tie} of {len(pairs)})")
            print(f"  control (game indicator): {len(e)}/{self.ind_n} measured, median {med:.1f}px "
                  f"({med / 41.875:.2f} tiles), p90 {e[int(.9 * len(e)) - 1]:.1f}px, "
                  f"{within1}/{len(e)} within 1 tile, {self.ind_miss} no indicator{bef}")
        else:
            print(f"  control (game indicator): 0/{self.ind_n} measured, {self.ind_miss} no indicator")

    def placement_report(self):
        if not self.place_n:
            return
        e = sorted(self.place_err)
        med = e[len(e) // 2]
        within1 = sum(1 for x in e if x <= 41.875)
        raw = sorted(self.place_raw); medr = raw[len(raw) // 2]
        print(f"  placement: {self.place_n} audited, median spawn err {med:.0f}px ({med / 41.875:.1f} tiles) "
              f"[raw {medr:.0f}px includes walk-off during the 0.7s frame], "
              f"{within1}/{self.place_n} within 1 tile, lane {self.place_lane}/{self.place_n} correct, "
              f"depth {self.place_depth}/{self.place_n} within 120px, {self.place_unseen} unseen")

    # ---- deploy -----------------------------------------------------------------------------------
    def _slot_crop(self, frame, slot):
        x = SLOTS[slot - 1][0]
        return frame[1135:1245, max(0, x - 70):min(frame.shape[1], x + 70)]

    def _selected(self, frame0, slot):
        """True if tapping a card actually selected it.

        In Clash Royale a selected card lifts out of the hand and the rest of the bar dims, so the slot's
        pixels change even though the arena does not. The hand is fixed UI, so camera movement cannot fake
        this; an unchanged slot crop means the tap missed (card mid-refill, or the slot was empty).
        """
        if frame0 is None:
            return True, None
        try:
            after = self.snap_raw()
        except Exception:
            return True, None
        a = self._slot_crop(frame0, slot).astype("int16")
        b = self._slot_crop(after, slot).astype("int16")
        if a.shape != b.shape:
            return True, None
        mad = float(abs(a - b).mean())
        return mad >= 5.0, mad

    def _indicator_avg(self, pre, aim, n=3, gap=0.14):
        """Indicator position from several held frames, median-combined.

        A single diff is noisy (~10-15 px) because the changed region also contains moving units and the card
        portrait. The finger is stationary while held, so the ring is the only part that stays put: taking the
        median of several independent readings removes most of that noise without changing what is measured.
        """
        xs, ys = [], []
        for _ in range(n):
            held = self.snap()
            got = self._indicator(pre, held, aim)
            if got:
                xs.append(got[0]); ys.append(got[1])
            time.sleep(gap)
        if not xs:
            return None
        xs.sort(); ys.sort()
        mid = len(xs) // 2
        return (xs[mid], ys[mid], len(xs))

    def _indicator(self, pre, held, aim):
        """Where does the GAME think we are pointing?

        Holding a card over the arena makes Clash Royale draw its placement indicator at the cell it will use.
        Comparing a frame taken while the finger is down with the frame immediately before it isolates that
        indicator (the arena is otherwise identical for 300 ms) without needing to know what colour it is.

        Returns (cx, cy, size) of the changed blob nearest the aim, or None. This is ground truth for card
        control: it is the game's own answer, not an inference from a unit detector that misses small bars.
        """
        try:
            from scipy import ndimage
            a = np.asarray(Image.fromarray(pre).convert("L"), dtype=np.int16)
            b = np.asarray(Image.fromarray(held).convert("L"), dtype=np.int16)
            if a.shape != b.shape:
                return None
            d = np.abs(b - a)
            x0 = max(0, aim[0] - 150); x1 = min(d.shape[1], aim[0] + 150)
            y0 = max(0, aim[1] - 150); y1 = min(d.shape[0], aim[1] + 150)
            m = d[y0:y1, x0:x1] > 28
            if m.sum() < 60:
                return None
            lab, n = ndimage.label(m)
            if n == 0:
                return None
            best = None
            for i in range(1, n + 1):
                ys, xs = np.where(lab == i)
                if len(ys) < 60:
                    continue
                cx = xs.mean() + x0
                cy = ys.mean() + y0
                dist = ((cx - aim[0]) ** 2 + (cy - aim[1]) ** 2) ** 0.5
                if best is None or dist < best[0]:
                    best = (dist, cx, cy, len(ys))
            if best is None:
                return None
            return (best[1], best[2], best[3])
        except Exception:
            return None

    def _tap_place(self, x, y, target, frame0, slot):
        for k in range(2):
            try:
                self.ch.touch(0, x, y); time.sleep(0.05); self.ch.touch(1, x, y)
            except Exception:
                self.ch.close(); time.sleep(0.35); self.ch.connect()
                continue
            time.sleep(0.18)
            ok, mad = self._selected(frame0, slot)
            if os.environ.get("CRA_PROBE") == "1":
                print(f"    [select] slot {slot} x={x} selection_changed={ok} mad="
                      f"{'n/a' if mad is None else round(mad, 1)}")
            if ok:
                try:
                    if os.environ.get("CRA_CLOSED_LOOP") == "1":
                        # Closed loop: hold, look at the game's indicator, move the finger until the indicator
                        # sits on the target, and only then release. Measuring alone cannot reach 100% - the
                        # residual is detector noise - but correcting against the same measurement does.
                        px, py = target[0], target[1]
                        ind = None
                        best_px, best_py, best_err = px, py, None
                        # pre MUST be captured BEFORE the press: the indicator is drawn while the finger is
                        # down, so a "before" frame taken after the press already contains it and the diff
                        # cancels it - that is why 4 of 12 deploys reported "no indicator" in the first run.
                        pre = self.snap()
                        self.ch.touch(0, px, py)
                        time.sleep(0.28)
                        e0 = None
                        for _ in range(5):
                            ind = self._indicator_avg(pre, (target[0], target[1]))
                            if ind is None:
                                break
                            dx, dy = ind[0] - target[0], ind[1] - target[1]
                            if e0 is None:
                                e0 = (dx * dx + dy * dy) ** 0.5
                            # Only correct when the measured miss is clearly outside the detector's own noise
                            # (~10-15 px). Correcting a 15 px reading chased noise and made it worse: three
                            # deploys went 17->21, 18->26, 22->29 px in the first closed-loop run.
                            err = (dx * dx + dy * dy) ** 0.5
                            if best_err is None or err < best_err:      # closest the loop ever got
                                best_err, best_px, best_py = err, px, py
                            if err <= 22:
                                break
                            px -= int(round(dx)); py -= int(round(dy))
                            px = max(8, min(792, px)); py = max(120, min(1075, py))
                            self.ch.touch(2, px, py)      # move the finger, keep holding
                            time.sleep(0.22)
                        # Release at the BEST point measured, not merely the last one. The loop is capped at five
                        # iterations and used to release wherever it happened to stop: that is exactly how the
                        # 44.9 px outlier appeared, even though an earlier iteration had been closer.
                        if best_err is not None and (px, py) != (best_px, best_py):
                            # move the finger back to the closest point before releasing: setting px/py alone
                            # released wherever the finger physically was, not where the best reading was taken
                            px, py = best_px, best_py
                            self.ch.touch(2, px, py)
                            time.sleep(0.16)
                        self.ch.touch(1, px, py)          # release here -> the card lands on the indicator
                        if best_err is None:
                            self.ind_miss += 1      # no indicator at ANY sample; a converged deploy is not a miss
                        self.ind_n += 1
                        if ind is None:
                            print(f"    [ctl] aim=({target[0]},{target[1]}) no indicator - released at ({px},{py})")
                        else:
                            dx, dy = ind[0] - target[0], ind[1] - target[1]
                            # report the error at the point we actually release from, not the final sample:
                            # d1 used to come from the last reading while the release used the best point
                            d1 = best_err if best_err is not None else (dx * dx + dy * dy) ** 0.5
                            self.ind_err.append(d1)
                            if e0 is not None:
                                self.ind_before.append(e0)
                            self.ind_shift.append(((px - target[0]) ** 2 + (py - target[1]) ** 2) ** 0.5)
                            print(f"    [ctl] aim=({target[0]},{target[1]}) before={'' if e0 is None else f'{e0:.0f}px'} "
                                  f"after={d1:5.1f}px {d1/41.875:4.2f}t shifted={self.ind_shift[-1]:.0f}px")
                    elif os.environ.get("CRA_VERIFY_PLACEMENT") == "1":
                        # press, hold long enough for the game to draw its placement indicator, look, then
                        # release on the same point - so the card is placed exactly as before
                        pre = self.snap()
                        self.ch.touch(0, target[0], target[1])
                        time.sleep(0.30)
                        held = self.snap()
                        self.ch.touch(1, target[0], target[1])
                        if os.environ.get("CRA_IND_DUMP") == "1":
                            try:
                                import datetime as _dt
                                _d = "runs/ind"
                                os.makedirs(_d, exist_ok=True)
                                _t = f"{_dt.datetime.now():%H%M%S}_{self.ind_n:02d}"
                                Image.fromarray(pre).save(f"{_d}/{_t}_pre.jpg", quality=80)
                                Image.fromarray(held).save(f"{_d}/{_t}_held.jpg", quality=80)
                                open(f"{_d}/{_t}_aim.txt", "w").write(f"{target[0]},{target[1]}")
                            except Exception:
                                pass
                        ind = self._indicator(pre, held, target)
                        self.ind_n += 1
                        if ind is None:
                            self.ind_miss += 1
                            print(f"    [ind] aim=({target[0]},{target[1]}) no indicator seen")
                        else:
                            dx = ((ind[0] - target[0]) ** 2 + (ind[1] - target[1]) ** 2) ** 0.5
                            self.ind_err.append(dx)
                            print(f"    [ind] aim=({target[0]},{target[1]}) game=({int(ind[0])},{int(ind[1])}) "
                                  f"d={dx:5.1f}px {dx/41.875:4.2f}t blob={ind[2]}")
                    else:
                        self.ch.touch(0, target[0], target[1]); time.sleep(0.06)
                        self.ch.touch(1, target[0], target[1])
                except Exception:
                    return False
                return True
            frame0 = None      # the card was not selected; a fresh comparison is not meaningful
        return False

    def _drag(self, x, y, target):
        pts = line(x, y, target[0], target[1], 18)
        try:
            self.ch.touch(0, *pts[0]); time.sleep(0.12)
            for p in pts[1:]:
                self.ch.touch(2, *p); time.sleep(0.008)
            time.sleep(0.12)
            self.ch.touch(1, *pts[-1])
            return True
        except Exception:
            self.ch.close(); time.sleep(0.35); self.ch.connect()
            return False

    def deploy(self, card, target):
        """Play a card, verified at every step.

        Three failure modes are handled explicitly, because each one was measured in the logs:
          * the slot is mid-refill (card animating out, replacement sliding in) - tapping it does nothing, so
            a slot that was used in the last 1.15 s is waited out first;
          * the card tap does not register - the selection is verified from the hand pixels and re-tapped at
            +-14 px before placing anything;
          * the retry re-aims the SELECT tap inside the card (+-18 px) rather than repeating the coordinate that
            just missed. There is no drag fallback: tap-tap is the only modality (drag was removed on request).
        """
        slot = card["slot"]
        self._last_deploy_reject = None
        nx, ny = SLOTS[slot - 1]
        x, y = card.get("x", nx), card.get("y", ny)
        # Affordability guard. Every un-playable card in the logs was a 3-cost Knight attempted at 3.1-5.3
        # elixir: the bar is read with a ~0.5 elixir error, so ">= cost" is not enough and the game refuses the
        # play with no feedback. Only attempt when there is a margin, and rest a card that failed twice.
        # Learned rest and cost floors are keyed by card name for confident reads. Low-confidence fallback
        # cannot use guessed names, so it keys the same learning by hand slot instead.
        e = self._pre_elixir
        blocked = self._deploy_block_reason(card, e)
        if blocked:
            self._last_deploy_reject = blocked
            return False
        # Opening window: use a smaller margin so the first card goes down while we still have elixir. The 0.45
        # margin exists because the bar reads with ~0.5 error, but at 0-20 s the cost of not playing (conceding
        # the first tower) is far worse than the cost of a refused tap.
        _t0b = getattr(self, "_battle_t0", None)
        _el = (time.time() - _t0b) if _t0b else 0.0
        _open_s = getattr(self.strategy, "opening_seconds", 0.0) or 0.0
        # The 0.45 margin covers the bar's ~0.5 reading error at 1x. At 2x/3x a refused tap costs far less,
        # because the bar refills in ~0.9 s - and the block-18 log showed 8 'unaffordable' attempts in a single
        # 3x match, i.e. real plays declined. Scale the margin down with the multiplier.
        _base_margin = getattr(self.strategy, "opening_margin", 0.15) if _open_s and _el < _open_s else 0.45
        margin = _base_margin if getattr(self, "_mult", 1.0) <= 1.0 else 0.28
        if e is not None and e < card["cost"] + margin:
            self._last_deploy_reject = "affordability_margin"
            return False
        gap = (1.15 / self._mult) - (time.time() - self._slot_used.get(slot, 0.0))
        if gap > 0:
            time.sleep(min(gap, 1.2))
        frame0 = getattr(self, "_frame", None)
        # Adaptive verification: the selection check costs an extra screencap (~0.7 s), so spend it only when
        # the tap is actually at risk - the slot was used moments ago, or its last deploy failed. Otherwise the
        # gesture is trusted and the next loop frame still verifies the play itself.
        since = time.time() - self._slot_used.get(slot, 0.0)
        risky = since < 2.2 or self._slot_failed.get(slot, False)
        if not risky:
            frame0 = None

        # Tap to select, tap to place - never a drag. A drag depends on velocity and path, and a release a few
        # pixels off lands the card somewhere else or nowhere; two discrete taps place exactly where the second
        # one lands. Retries move the SELECT tap (the only part that can miss), not the placement.
        attempts = [(x, "tap"), (x - 14, "tap"), (x + 14, "tap"), (nx, "tap")]
        for ax, mode in attempts:
            ok = self._drag(ax, y, target) if mode == "drag" else self._tap_place(ax, y, target, frame0, slot)
            if not ok:
                continue
            self._slot_used[slot] = time.time()
            self._slot_failed[slot] = False
            self._card_rest.pop(card["name"], None)
            self._fails.pop(card["name"], None)
            self._slot_rest.pop(slot, None)
            self._slot_need.pop(slot, None)
            self._pending_cost = getattr(self, '_pending_cost', {})
            self._pending_cost[card["name"]] = card["cost"]
            self._pending = {"slot": slot, "name": card["name"], "target": target, "x": ax, "tries": 0,
                             "low_conf": bool(card.get("low_conf")),
                             "cost": min(float(card["cost"]), 2.0) if card.get("low_conf") else card["cost"]}
            if os.environ.get("CRA_PROBE") == "1":
                print(f"    [deploy] {card['name']} slot {slot} via {mode} @x={ax} "
                      f"sat={card.get('sat')} val={card.get('val')} elixir={self._pre_elixir}")
            return True
        self._pending = None
        self._last_deploy_reject = "selection_failed"
        print(f"    [deploy] {card['name']} slot {slot}: all attempts failed")
        return False

    def _reset_tower_timeline(self):
        """A tower timeline belongs to one match: counts, debounce streaks and event times all start at zero.

        Without this the Runner — which plays a whole block of 48 matches — carried match 1's closing counts
        into every later match, so a fresh match that started 2 vs 3 could never register a drop.
        """
        self._tw = None

    def play_match(self, max_s=200, verbose=True):
        """One screencap per decision.

        The old loop took a frame to decide, then two more (before/after) to measure the elixir the
        deploy spent, and slept 1.4-1.6 s per iteration. `adb exec-out screencap` costs ~1.0 s, so a
        decision cost 5-6 s: measured 12 deploys in a 175 s match, with elixir sitting at the cap and
        leaking. Speed matters more than the spent= telemetry: decide from one frame, deploy, short
        pause, and infer spend from the next frame.
        """
        t0 = time.time()
        self._t0 = t0
        self._battle_t0 = None          # set at the first frame with readable elixir
        self._reset_tower_timeline()    # per match, not per Runner: see _reset_tower_timeline
        log = []
        spends = []
        miss = 0
        _frames = []
        if os.environ.get("CRA_DUMP") == "1":
            import datetime
            import queue as _q
            import threading
            self._dump_dir = os.path.join("runs", "frames", f"{datetime.datetime.now():%H%M%S}")
            os.makedirs(self._dump_dir, exist_ok=True)
            self._dump_n = 0
            # Writer thread: the capture path must never wait on disk (see _dump's docstring).
            self._dump_q = _q.Queue(maxsize=120)
            _t = threading.Thread(target=self._dump_worker, args=(self._dump_q,), daemon=True)
            _t.start()
        self._slot_used = getattr(self, '_slot_used', {})
        self._slot_failed = getattr(self, '_slot_failed', {})
        self._card_rest = getattr(self, '_card_rest', {})
        self._slot_failed = getattr(self, '_slot_failed', {})
        self._card_rest = getattr(self, '_card_rest', {})
        search_off = False          # set when a searched cell has twice failed to actually deploy
        _no_spend = 0
        _last_elixir = None
        self.opp = OpponentModel()
        self._opp_t = time.time()
        # Opponent strength, captured once per match. Nothing in the record said who we were playing, so a loss to
        # a 2,000-cup player and a loss to a 200-cup player looked identical. The cup count sits in the HUD for the
        # whole match; one OCR read a few seconds in is enough. Fails soft: an unreadable frame stores None.
        self._opp_trophies = None
        self._opp_trophies_tried = False
        while time.time() - t0 < max_s:
            _t0 = time.time()
            frame = self.snap_raw()
            st = self.sen.read(frame)
            self._last_state = st          # last battle state; the result row carries its next_card
            _n = int(getattr(self, "_sense_n", 0)) + 1
            self._sense_n = _n
            if verbose and _n % 30 == 0:
                print(sense_line(st, _n))
            # Result-screen probe. The result screen still yields a readable elixir value, so the unreadable-frame
            # guard never fires and the loop keeps 'playing' a screen that is over - measured in run 26: decisions
            # stopped at t=172.5 s but the match ran to the 200 s cap, by which time the reward pick's 30 s clock had
            # expired (tokens=0 on that row). OCR every 10th frame (~4 s) and stop as soon as the end markers show.
            if _n % 10 == 0:
                try:
                    _p = "/tmp/cra_probe.png"
                    Image.fromarray(frame).save(_p)
                    _toks = [t["text"] for t in ocr(_p)]
                    _j = " ".join(_toks)
                    if is_result_screen(_toks) and BATTLE_HUD not in _j:
                        if verbose:
                            print(f"  [campaign] result screen at t={time.time()-t0:.0f}s - ending the match now")
                        break
                except Exception:
                    pass
            # Tower timeline, DEBOUNCED, and owned by ONE match (see autoplay/tower_timeline.py). The dict this
            # used to be lived on the Runner, which survives a whole block, so match 1's closing counts became
            # every later match's baseline: block 58 logged tower events in 1 of 48 matches.
            _ours = len(st.get("our_towers") or [])
            _theirs = len(st.get("enemy_towers") or [])
            # A frame with NO towers on either side is not a battle frame. Run 27's first two matches both read
            # ours 2->0 AND theirs 3->0 at t=41-42 s - exactly the 44 s trial boundary, where the intermission screen
            # replaces the HUD - and the timeline turned that into "LOST a tower" on every trial change.
            _transition = (_ours == 0 and _theirs == 0)
            if self._tw is None and not _transition:
                # A ladder match always starts with two towers a side. The HP-bar detector sometimes reads
                # a stray third bar in the first frames (3 of 36 matches on 12-19, 14 of 140 on 12-18) or
                # misses one (2/1, 2/0), and a baseline of 3 then turns the REAL 3->2 drop into a phantom
                # "TOOK a tower" (logged in every start-2/3 match). Baseline the ladder timeline at 2/2.
                _o, _t = _ours, _theirs
                if self.mode == "ladder" and (_o, _t) != (2, 2):
                    _o, _t = 2, 2
                self._tw = TowerTimeline(_o, _t)
                print(f"    [towers] start ours={_o} theirs={_t}")
            elif self._tw is not None and not _transition:
                _before = (self._tw.ours, self._tw.theirs)
                for _kind, _t in self._tw.update(_ours, _theirs, time.time() - t0):
                    if _kind == "LOST":
                        print(f"    [towers] LOST a tower at t={_t}s (ours {_before[0]}->{self._tw.ours})")
                    else:
                        print(f"    [towers] TOOK a tower at t={_t}s (theirs {_before[1]}->{self._tw.theirs})")
            if not self._opp_trophies_tried and time.time() - t0 > 2.5:
                self._opp_trophies_tried = True
                try:
                    from .opp_tier import read_frame, save_frame
                    _p = save_frame(frame, "/tmp/cra-opp-tier.png")
                    if _p:
                        self._opp_trophies = read_frame(_p)
                        if self._opp_trophies:
                            print(f"  opponent trophies: {self._opp_trophies}")
                except Exception as _e:
                    print(f"  [opp-tier] read failed: {_e}")
            # Hand identity sanity: a name that is NOT in the equipped deck cannot be right. Block 20 logged
            # 21 failed deploys, every one of them "Goblins" - not in this deck (it runs Spear Goblins) - so
            # each tap aimed at a card the slot did not hold and spent nothing. Map an off-deck name onto the
            # single deck card it is a substring of, and take costs from the deck list.
            try:
                from .cards import DECK as _DECK
                _names = [d[0] for d in _DECK]
                _costs = {d[0]: d[1] for d in _DECK}
                for _h in (st.get("hand") or []):
                    _n = (_h.get("name") or "")
                    if not _n:
                        continue
                    if _n in _names:
                        _h["cost"] = _costs.get(_n, _h.get("cost"))
                        continue
                    _cand = [d for d in _names if _n.lower() in d.lower() or d.lower() in _n.lower()]
                    if len(_cand) == 1:
                        _h["name_raw"] = _n
                        _h["name"] = _cand[0]
                        _h["cost"] = _costs.get(_cand[0], _h.get("cost"))
            except Exception:
                pass
            # CRA_DUMP=1 writes every frame the bot actually saw. Recording the device with screenrecord
            # instead is not an option: on this tablet it makes screencap return black frames, so the bot
            # loses the elixir row, declares the match over after 11 s and books a loss that never happened.
            _frame_ms = (time.time() - _t0) * 1000
            _frames.append(_frame_ms)
            self._frame = frame
            if st.get("elixir") is not None and self._battle_t0 is None:
                self._battle_t0 = time.time()
            self._verify_pending(st)
            if getattr(self, "mode", "ladder") == "campaign":
                self._campaign_probe_deck(frame)   # every frame now, ~3 ms
            # Elixir rate changes with match time: 1x for the first 3 minutes, 2x in overtime, 3x in sudden
            # death. The bot has to know which clock it is on, otherwise it cycles at a 1x cadence while the
            # opponent is generating double, which is how a 4,700-conceded loss still shows 0 damage dealt.
            elapsed = 0.0 if self._battle_t0 is None else time.time() - self._battle_t0
            # Clash Royale doubles elixir for the last minute of regular time (120 s elapsed of a 3-minute
            # match), then triples in overtime. The old thresholds (180/240) meant the bot never recognised
            # double elixir in a normal match - every game ended before 180 s - so it always played the 1x
            # cadence while the opponent was on 2x.
            mult = 1.0 if elapsed < 120 else (2.0 if elapsed < 180 else 3.0)
            st["elapsed"] = elapsed
            st["elixir_mult"] = mult
            st["hand_gap"] = getattr(self.sen, "hand_gap", None)
            _now = time.time()
            _elixir = st.get("elixir")
            st["low_conf_blocked_slots"] = [
                h.get("slot") for h in (st.get("hand") or [])
                if self._slot_rest.get(h.get("slot"), 0) > _now
                or (_elixir is not None and self._slot_need.get(h.get("slot"), 0) > _elixir)
            ]
            # Opponent model: every enemy unit first sighted is one card he played, so the model can say what
            # archetype he is running and how much elixir he has already committed (a floor, not an estimate).
            try:
                self.opp.observe(st.get("new_enemy"), float(st.get("elapsed") or 0.0))
                st["opp"] = self.opp.summary_at(float(st.get("elapsed") or 0.0),
                                                float(st.get("elixir_mult") or 1.0))
                if verbose and time.time() - self._opp_t > 30:
                    self._opp_t = time.time()
                    print(f"    [opp] {self.opp.line()}")
            except Exception as e:
                if verbose:
                    print(f"    [opp] model failed: {e}")
            # Elixir accounting per match. 1x generation is one elixir per 2.8 s; anything sitting at the cap is
            # thrown away. Both numbers are derived from the SAME frames the bot decides on, so "waste" here is
            # measured, not estimated from decisions.
            _dt = 0.0 if self._elix_t is None else max(0.0, time.time() - self._elix_t)
            if _dt > 0 and st.get("elixir") is not None and self._elix_last is not None:
                _gen = _dt * mult / 2.8
                self.elix_gen += _gen
                if self._elix_last >= 9.9 or st["elixir"] >= 9.9:
                    self.elix_leak += _gen
                # (elixir deltas are not used for spend: deploys hidden behind unreadable frames vanish)
            if st.get("elixir") is not None:
                self._elix_last = st["elixir"]
                self._elix_t = time.time()
            hand = st.get("hand") or []
            # Count with the SAME formula the gate uses. Fixing engine._hand_gap() alone left this line summing
            # four margins against 0.15, so the recorded "low-confidence %" was still the affordability-confounded
            # statistic (0.434 on a frame whose gate value is 0.108 - 4x apart, same frame) and could not
            # validate the gate at all. The gate also only considers *playable* slots, so the all()-check here
            # must too, or a hand with one affordable confident card is counted unreadable.
            if _is_low_conf(hand, st.get("elixir"), self.strategy):
                self.low_conf_decisions += 1
            self._mult = mult
            _now = time.time()
            if os.environ.get("CRA_PROBE") == "1" and _now - getattr(self, "_last_status", 0) >= 8.0:
                self._last_status = _now
                hd = " ".join(f"{h['name'][:4]}{h['cost']}{'*' if not h.get('ready', True) else ''}"
                              f"@{h.get('sat')}/{h.get('val')}" for h in (st.get('hand') or []))
                print(f"    [clock] t={elapsed:.0f}s elixir_rate={mult:.0f}x elixir={st.get('elixir')} "
                      f"conf={st.get('elixir_conf')} hand: {hd}")
            if st["elixir"] is None:
                # In the campaign (混沌試煉) a 選擇隨機事件 draft pops INSIDE the match - every 44 s a trial ends and
                # the draft appears. Without this the bot counted four unreadable frames, declared "match over
                # after 12s" and handed back a screen that was actually a draft offering 哥布林巨人.
                if miss >= 1 and getattr(self, "mode", "ladder") == "campaign":
                    try:
                        _toks, _ = self._ocr_screen("runs/midmatch_event.png")
                        _texts = [t["text"] for t in _toks]
                        _joined = " ".join(_texts)
                        if meta_mod.screen_state(_texts) in ("event", "card_choice"):
                            if self._handle_event_screen(toks=_toks):
                                miss = 0
                                continue
                        # Trial intermission: 離混沌試煉N開始還有 with the 0:44 clock. Nothing to tap, the match simply
                        # is not on screen - treating it as 'over' ended matches at 40 s and 109 s.
                        if "開始還有" in _joined or meta_mod.is_countdown(_texts):
                            miss = 0
                            time.sleep(0.5)
                            continue
                    except Exception:
                        pass
                # A single unreadable frame is not the end of a match: a deploy animation, a troop covering
                # the bar or a transient overlay all hide the elixir row. Declaring the match over on the
                # first miss ended three v6.5 matches after 14-20 s with 4-5 deploys.
                miss += 1
                if miss < 4:
                    time.sleep(0.4)
                    continue
                if verbose:
                    self._last_frames = len(_frames)
                    if _frames:
                        print(f"  frame time: mean {sum(_frames)/len(_frames):.0f} ms "
                              f"over {len(_frames)} frames")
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
                # Identity is decoded by injective assignment (cards_hist.assign), so duplicate names are
                # impossible by construction and the old "resolve the ambiguous read" block was dead code.
                self._pre_units = st.get("all_units") or []
                self._pre_elixir = st.get("elixir")
                self._pre_elixir_conf = st.get("elixir_conf")
                _t_dep = time.time()
                deployed = self.deploy(act["card"], act["target"])
                if deployed:
                    self.elix_spent += float(act["card"]["cost"])     # definitive: the card was consumed
                else:
                    reason = self._last_deploy_reject or "unknown"
                    self.deploy_rejections[reason] = self.deploy_rejections.get(reason, 0) + 1
                self.deploy_attempts += 1
                if os.environ.get("CRA_PROBE") == "1":
                    # before-list from the SAME detector the audit uses, on the decision frame. Using the
                    # perception list meant any unit that static-suppression had dropped counted as "new"
                    # afterwards, so the audit locked onto one persistent unit and reported the identical
                    # land coordinate for four different cards.
                    _pre_raw = [u for u in self.sen._bars(self._frame)
                                if u["w"] <= 45 and u["y"] < 1080 and u.get("side") == "ours"]
                    self._audit_placement(act, _pre_raw, before, _t_dep)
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
        self.deploy_report()
        if verbose:
            print(f"  deploys/min: {self.deploys / ((time.time()-t0)/60):.1f} "
                  f"(confirmed; attempts={len(spends)})")
        self.elixir_report()
        self.indicator_report()
        # self.placement_report()   # unit-spawn audit: cannot see ~half the spawns, kept for reference only
        return log

    def _spawn_recorder(self, tag, n):
        return subprocess.Popen(
            ["adb", "-s", SERIAL, "shell", "screenrecord", "--time-limit", "180",
             "--bit-rate", "2500000", f"/sdcard/rec_{tag}_{n}.mp4"])

    def _record_chain(self, tag):
        """Keep the recorder alive past 180 s.

        adb screenrecord caps a single file at 180 s. The old code said "180 s per file, chained" but set _rec_n=1
        and never incremented it, so every match that ran into overtime lost its final 4-20 s - exactly the part
        worth reviewing. Measured 2026-12-10: 45 of 45 clips were exactly 180 s and no _2 segment existed, while
        matches ran 172-200 s.
        """
        while True:
            proc = getattr(self, "_rec_proc", None)
            if proc is None:
                return
            proc.wait()
            if getattr(self, "_rec_stopping", False):
                return
            self._rec_n += 1
            try:
                self._rec_proc = self._spawn_recorder(tag, self._rec_n)
            except Exception as e:
                print(f"  recording chain stopped at segment {self._rec_n}: {e}")
                self._rec_proc = None
                return

    def _record_start(self, tag):
        """screenrecord the match, chained across as many 180 s segments as it takes."""
        self._rec = []
        try:
            self._rec_n = 1
            self._rec_files = []
            self._rec_stopping = False
            self._rec_proc = self._spawn_recorder(tag, 1)
            self._rec_thread = threading.Thread(target=self._record_chain, args=(tag,), daemon=True)
            self._rec_thread.start()
        except Exception as e:
            print(f"  recording unavailable: {e}")
            self._rec_proc = None

    def _record_stop(self, tag):
        if not getattr(self, "_rec_proc", None):
            return []
        # stop the live segment so its tail is written, then let the chain exit
        self._rec_stopping = True
        subprocess.run(["adb", "-s", SERIAL, "shell", "pkill", "-INT", "screenrecord"], capture_output=True)
        time.sleep(1.5)
        try:
            self._rec_thread.join(timeout=15)
        except Exception:
            pass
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

    def _ocr_screen(self, path="runs/campaign_screen.png"):
        """Snapshot + OCR through the frame-signature cache.

        The draft pick timer is then not on the OCR critical path: an unchanged screen reuses the previous tokens
        and choose_event runs in pure Python (~microseconds), so the tap goes out on the first poll.
        """
        img = self.snap(path)
        toks = self._ocr_cache.tokens(img, lambda: ocr(path))
        return toks, img

    def _handle_event_screen(self, tries=3, toks=None):
        """Campaign mode inserts a '選擇隨機事件' draft between battles - pick by deck, skip when nothing fits.

        Decision lives in autoplay.meta.choose_event_detail (tested): an option that buffs a card in the current
        deck beats a skip token; nothing matching, or both matching, means skip. Purchase tokens on screen abort
        immediately - this screen sits right next to the pass/shop UI. Tokens are cached by frame signature so a
        re-polled draft screen does not pay OCR again.
        """
        try:
            from .cards import DECK
            deck = getattr(self, "campaign_deck", None) or [n for n, _, _, _ in DECK]
            for i in range(tries):
                cur = toks if (i == 0 and toks is not None) else None
                if cur is None:
                    cur, _ = self._ocr_screen("runs/event_probe.png")
                # Pre-battle card draft (「選擇您的卡牌」): two cards offered, ~21 s clock, nothing selected until one is
                # tapped - the game then prints 「請先選擇卡牌」 if the clock runs out and the stage starts with no pick.
                if meta_mod.screen_state([t["text"] for t in cur]) == "card_choice":
                    pt = meta_mod.card_choice_target(cur) or (350, 550)
                    print(f"  [campaign] pre-battle card draft - tapping option at {pt}")
                    self._campaign_tap(pt)
                    return True
                # Round 1 of a match is the pick that becomes the legendary event at round 4 -> never skip it.
                _first = getattr(self, "_event_drafts", 0) == 0
                detail = meta_mod.choose_event_detail(cur, deck, force_choose=_first)
                kind = detail.get("kind")
                if kind is None:
                    return False
                x, y = detail["x"], detail["y"]
                self._last_event_choice = detail.get("option")
                if kind == "skip":
                    print(f"  [campaign] event - neither option fits the deck, tapping 跳過選擇 at ({x},{y})")
                else:
                    print(f"  [campaign] event - taking {detail.get('option')} at ({x},{y})")
                self.ch.touch(0, x, y); time.sleep(0.05); self.ch.touch(1, x, y)
                self._event_drafts = getattr(self, "_event_drafts", 0) + 1
                self._ocr_cache.invalidate()
                time.sleep(0.5)
                return True
        except Exception as e:
            print(f"  [campaign] event-screen check skipped: {e}")
        return False

    def _campaign_probe_deck(self, frame, every=25):
        """Re-run deck discovery mid-match so the set grows past the first 3-4 cards.

        At battle start only ~4 distinct cards have been seen (the hand + preview); the rest appear as cards cycle.
        Each probe unions confident names into self.campaign_deck and rebuilds templates when the set grows, so the
        reader is not left identifying 8 cards with 4 templates.
        """
        try:
            from .deck_discovery import discover_deck
            from .cards_hist import build_art_from
            # Vote accumulation, measured (docs/CAMPAIGN-READER.md): one frame only ever holds 4 cards, so a single
            # probe can only ever name those. Accumulating per frame over the whole match reaches 8 distinct by ~40 s,
            # and a margin gate of 0.05 is 1.00 precise on the relabelled fixture (0.02-0.05 is 0.98, <0.02 is 0.58).
            # discover_deck costs ~3 ms per frame, so this runs every frame instead of every 25th (~16 s apart, which
            # is why run 21 had only 7 of 8 by t=165 s).
            votes = getattr(self, "_deck_votes", None)
            if votes is None:
                votes = self._deck_votes = {}
            res = discover_deck([frame], min_margin=0.05)
            for c in res.get("cards") or []:
                votes[c["name"]] = votes.get(c["name"], 0) + int(c.get("votes") or 1)
            # Sticky opening names. Run 23 showed the re-rank DELETING cards: read "Executioner · Tombstone ·
            # Rocket · Princess" then "grew to 8: Executioner · The Log · Mega Minion · Earthquake · Arrows ·
            # Ice Spirit · Heal Spirit · Electro Wizard" - three of the four opening names gone. A card seen at
            # battle start is in the deck; only APPEND the names the votes bring in.
            pinned = [n for n in (getattr(self, "_deck_pinned", None) or []) if isinstance(n, str)]
            ranked = [n for n, _ in sorted(votes.items(), key=lambda kv: -kv[1]) if n not in pinned]
            top = (pinned + ranked)[:8]
            cur = list(getattr(self, "campaign_deck", []) or [])
            if len(cur) >= 8:
                return                      # a deck is 8 cards: once full, stop churning the templates
            if top and (len(top) > len(cur) or not set(cur) <= set(top)):
                self.campaign_deck = top
                self.sen.tpl = build_art_from(self.campaign_deck)
                print(f"  [campaign] deck grew to {len(self.campaign_deck)}: {' · '.join(self.campaign_deck)}")
        except Exception as e:
            print(f"  [campaign] mid-match deck probe skipped: {e}")

    def _learn_campaign_deck(self, n=6, wait=0.5):
        """Read the deck from the hand itself, since the campaign deals a different one every match.

        There is no deck screen and the cards carry no text, so this uses the open-vocabulary matcher over all 120
        assets (autoplay.deck_discovery): each hand slot's top-1 with its margin, accumulated over a few frames. Only
        confident sightings are kept; the event chooser then judges options against THIS deck instead of the ladder one.
        """
        try:
            from .deck_discovery import discover_deck
            frames = []
            for i in range(n):
                frames.append(self.snap(f"runs/camp_deck_{i}.png"))
                time.sleep(wait)
            res = discover_deck(frames)
            cards = res["cards"]
            names = [c["name"] for c in cards if c.get("confidence", 0) >= 0.3][:8]
            if len(names) < 4:                      # too strict: keep the top hits instead of reading nothing
                names = [c["name"] for c in cards[:4]]
            if not names:
                return
            self.campaign_deck = names
            self._deck_pinned = list(names)     # the opening read is kept: the vote re-rank must not delete it
            self._deck_votes = {}               # fresh match, fresh votes
            # Point the HAND READER at these cards. Without this the event chooser knew the dealt deck but
            # senses.Senses still scored the hand against the ladder deck, so every decision stayed LOW-CONF.
            try:
                from .cards_hist import build_art_from
                self.sen.tpl = build_art_from(names)
            except Exception as e:
                print(f"  [campaign] template rebuild failed: {e}")
            print(f"  [campaign] deck read from the hand ({len(names)}): {' · '.join(names)}")
        except Exception as e:
            print(f"  [campaign] deck read skipped: {e}")

    def _campaign_tap(self, pos, wait=1.2):
        x, y = pos
        self.ch.touch(0, x, y); time.sleep(0.05); self.ch.touch(1, x, y)
        self._ocr_cache.invalidate()
        time.sleep(wait)

    def _campaign_enter(self, tries=7):
        """From the lobby: mode icon -> 選卡混沌試煉 -> back to lobby -> 對戰.

        Three screens, each needing its own tap, and the trial entry is no longer named on the lobby (每日額外獎勵 is
        gone). Earlier versions tapped once and assumed the rest would happen, giving 'could not reach a battle' while
        the tablet sat on the mode list. Each iteration re-reads the screen and performs the single action that applies.
        """
        picked = getattr(self, "_campaign_mode_picked", False)
        for _ in range(tries):
            self._campaign_mode_picked = picked
            toks, _ = self._ocr_screen("runs/campaign_lobby.png")
            texts = [t["text"] for t in toks]
            if meta_mod.screen_state(texts) == "event":
                self._handle_event_screen(toks=toks)
                return True
            # Once 選卡混沌試煉 has been chosen the lobby looks exactly as before (icon + timer), so re-detecting the
            # entry would loop icon -> list -> icon forever. After the pick, the next action is 對戰.
            if picked:
                if self.tap_label("對戰", "戰鬥"):
                    time.sleep(2.0)
                    continue
                time.sleep(0.8)
                continue
            pos = meta_mod.campaign_entry_target(toks)
            if pos:
                print(f"  [campaign] entry tap at {pos}")
                self._campaign_tap(pos, wait=2.0)
                if pos[1] > 850 and pos[0] < 400:
                    picked = True          # tapped the 選卡混沌試煉 row in the mode list
                continue
            if self.tap_label("對戰", "戰鬥"):
                time.sleep(2.0)
                continue
            time.sleep(0.8)
        self._campaign_mode_picked = True
        return False

    def _campaign_pick_reward(self, tries=3):
        """Answer the result-screen pick BEFORE 確定.

        The result screen carries a ~30 s reward pick (獎勵: chest vs 375 gold) and sometimes the
        「離開這個回合？」 dialog. Both must be answered before 確定 or the pick is lost
        (時間到，沒有禮物代幣). Measured 2026-12-15: reward_pick_target never ran in production because
        _campaign_dismiss_result called safe_claim_target first, which matches 確定 and returns.
        """
        for _ in range(tries):
            toks, _ = self._ocr_screen("runs/campaign_pick.png")
            stay = meta_mod.leave_dialog_target(toks)
            if stay:
                print(f"  [campaign] leave dialog - tapping 留下 at {stay}")
                self._campaign_tap(stay, wait=1.2)
                continue
            box = meta_mod.reward_pick_target(toks)
            if box:
                print(f"  [campaign] reward pick at {box}")
                self._campaign_tap(box, wait=1.0)
                continue
            break
        return False

    def _campaign_dismiss_result(self, toks=None):
        """Dismiss a campaign result screen through the purchase-safe target, never a blind tap."""
        if toks is None:
            toks, _ = self._ocr_screen("runs/campaign_result.png")
        # The pick goes first: safe_claim_target matches 確定 and would otherwise dismiss the screen with the
        # choice unlocked, which is exactly how every earlier match expired its pick.
        self._campaign_pick_reward()
        toks, _ = self._ocr_screen("runs/campaign_result2.png")
        target = meta_mod.safe_claim_target(toks)
        if target:
            self._campaign_tap(target, wait=1.6)
            return True
        self.dismiss()
        return False

    def _campaign_wait_battle(self, tries=70, max_s=150):
        """Advance stage header / countdown / draft / result screens until a real battle frame is visible."""
        t0 = time.time()
        n = 0
        self._purchase_backs = 0
        while n < tries and (time.time() - t0) < max_s:
            img = self.snap("runs/campaign_screen.png")
            st = self.sen.read(img)
            if self._in_battle(st):
                self._learn_campaign_deck()
                return True
            toks = self._ocr_cache.tokens(img, lambda: ocr("runs/campaign_screen.png"))
            texts = [t["text"] for t in toks]
            stage = meta_mod.campaign_stage(texts)
            if stage is not None and stage != self.stage:
                self.stage = stage
                print(f"  [campaign] stage {stage}")
            state = meta_mod.screen_state(texts)
            if state == "purchase":
                # The lobby itself carries purchase words now (a 特惠/解鎖 promo banner), so 'purchase' here is often
                # the lobby with an advert on it. Only a screen with no 對戰 button is a real shop/offer panel.
                if "對戰" in " ".join(texts):
                    state = "lobby"
                else:
                    # An offer panel after a match ends the run early ('purchase screen in the way', run 24). Press
                    # the BACK key instead of tapping: back can never buy anything, and the loop re-reads the
                    # screen next iteration (bounded, so a stuck panel still gives up eventually).
                    _backs = getattr(self, "_purchase_backs", 0) + 1
                    self._purchase_backs = _backs
                    if _backs > 3:
                        print("  [campaign] purchase screen in the way - refusing to tap")
                        return False
                    print("  [campaign] offer panel in the way - pressing BACK (never tapping a purchase button)")
                    subprocess.run(["adb", "-s", SERIAL, "shell", "input", "keyevent", "4"], capture_output=True)
                    time.sleep(1.0)
                    n += 1
                    continue
            if state == "card_choice":
                # 選擇您卡牌 - two cards offered on a ~20 s clock. It was not handled here (only inside
                # _handle_event_screen), so the draft expired and the match started on a fallback deck.
                pt = meta_mod.card_choice_target(toks)
                if pt:
                    print(f"  [campaign] pre-battle card draft - tapping {pt}")
                    self._campaign_tap(pt, wait=1.5)
                n += 1
                continue
            if state == "event":
                self._handle_event_screen(toks=toks)
                n += 1
                continue
            if state == "result":
                self._campaign_dismiss_result(toks)
                n += 1
                continue
            if state == "lobby" or meta_mod.is_campaign_lobby(texts):
                self._campaign_enter(tries=5)      # one iteration can only do one tap; the entry needs three
                n += 1
                continue
            if stage is not None or meta_mod.is_countdown(texts):
                time.sleep(0.35)          # stage header / countdown: wait for the battle to load
                n += 1
                continue
            # Unknown screen with almost no readable text: the campaign opens a chest / reward reveal animation
            # (OCR returns nothing at all). It only advances when tapped, so a passive wait here ends in
            # 'could not reach a battle' - which is exactly what stopped the run after the first win.
            if "點擊打開" in " ".join(texts):
                print("  [campaign] chest/reward reveal - tapping 點擊打開")
                self._campaign_tap((400, 700), wait=1.5)
                n += 1
                continue
            # Card reveal (a chest reward): 「弓箭手 / 普通卡 / x20 / 9級 / 148/800」 - five tokens, no button, and
            # the x<number> rule below only fires at <=3 tokens. Run 34 hit exactly this and stopped with
            # "could not reach a battle". Any rarity word means a revealed card: tap the centre to advance.
            if any(k in " ".join(texts) for k in ("普通卡", "稀有卡", "史詩卡", "傳奇卡", "英雄卡")):
                print("  [campaign] card reveal - tapping the centre to advance")
                self._campaign_tap((400, 700), wait=1.5)
                n += 1
                continue
            # Reward card mid-reveal (金幣 X500): OCR yields one or two tokens only and nothing to press.
            if len(texts) <= 3 and re.search(r"[Xx×]\s?\d", " ".join(texts)):
                print("  [campaign] reward card - tapping the centre to advance")
                self._campaign_tap((400, 700), wait=1.5)
                n += 1
                continue
            if not texts:
                print("  [campaign] unreadable screen (reward reveal?) - tapping the centre to advance")
                self._campaign_tap((400, 700), wait=1.5)
                n += 1
                continue
            time.sleep(0.5)
            n += 1
        return self._in_battle(self.sen.read(self.snap()))

    def run_campaign(self, max_matches=10, max_s=200, verbose=True):
        """Campaign loop: lobby entry -> draft (fast) -> stage header/countdown -> battle -> result -> next stage."""
        results = []
        self._campaign_mode_picked = False       # each run re-selects the mode from scratch
        self._campaign_enter()
        for _ in range(max_matches):
            self._event_drafts = 0
            if not self._campaign_wait_battle():
                print("  [campaign] could not reach a battle")
                break
            tag = time.strftime("%H%M%S")
            recording = os.environ.get("CRA_RECORD") == "1"
            if recording:
                self._record_start(tag)
            _t0 = time.time()
            self.play_match(max_s, verbose)
            dur = time.time() - _t0
            if recording:
                self._record_stop(tag)
            res = None
            # Answer the pick immediately: the 30 s clock starts when the result screen appears, and every second
            # spent polling for the banner before touching the box is a second closer to 時間到.
            self._campaign_pick_reward(tries=1)
            for _ in range(12):
                time.sleep(2.0)
                r, img = self.read_result()
                if r:
                    res = r
                    break
            if not res:
                print("  [campaign] no result detected; retrying")
                continue
            res["strategy"] = self.strategy.version
            res["deploys"] = self.deploys
            res["defends"] = self.defends
            res["duration_s"] = round(dur, 1)
            row = build_campaign_row(res, self.stage, self._last_event_choice)
            _append_jsonl(RESULT_LOG, row)
            print(campaign_log_line(row))
            results.append(row)
            self._campaign_dismiss_result()
            self._last_event_choice = None
            self.deploys = self.defends = 0
            self.deploy_attempts = 0
            self.deploy_rejections = {"card_rest": 0, "slot_rest": 0, "learned_floor": 0,
                                      "slot_floor": 0, "affordability_margin": 0,
                                      "selection_failed": 0}
            self.low_conf_decisions = 0
            self._slot_need.clear()
            self._slot_rest.clear()
            self.elix_gen = self.elix_spent = self.elix_leak = 0.0
            self._elix_last = None
            self._elix_t = None
            self._pending = None
            self._pre_elixir = None
            self._slot_used = {}
            self._slot_failed = {}
            self._card_rest = {}
            self._fails = {}
            # The ladder loop resets this per match; run_campaign did not, so 'deploys' in the campaign summary was
            # cumulative across matches (run 20: 21, 57, 94, 111, 148, 171 - monotonic, which is how I spotted it).
            self.played_by = {"hand": 0, "elixir": 0, "retried": 0, "gaveup": 0, "unknown": 0, "unaffordable": 0}
        # The run's LAST result screen is still up when the loop exits, and its reward pick has a ~30 s clock: run 25
        # ended with '時間到，沒有禮物代幣' on the tablet for exactly this reason. Answer it (and dismiss) once more.
        try:
            self._campaign_pick_reward(tries=2)
            self._campaign_dismiss_result()
        except Exception as e:
            print(f"  [campaign] final result cleanup skipped: {e}")
        return results

    def run_once(self, max_s=200, verbose=True):
        self._handle_event_screen()
        if self.ensure_lobby() != "battle":
            print("  could not start a battle")
            return None
        tag = time.strftime("%H%M%S")
        recording = os.environ.get("CRA_RECORD") == "1"
        if recording:
            self._record_start(tag)
        _t_start = time.time()
        log = self.play_match(max_s, verbose)
        self._last_match_s = time.time() - _t_start
        videos = self._record_stop(tag) if recording else []
        # A real match cannot end in under 30 s; and if it ended that fast with almost no plays, the "match" was
        # the PREVIOUS result screen being read as a game. Block 24 recorded a 21 s / 4-deploy loss that way, which
        # the old guard (exactly 0 deploys, under 20 s) let through.
        # A real match cannot end inside 45 s. Block 41 booked a 33 s / 8-deploy "loss" against the previous result
        # screen; the old guard (under 30 s AND <= 6 deploys) missed it by three seconds and two plays.
        # A stale result banner can also be accepted mid-length - reported as a 57 s "3-crown win" while the
        # recording showed the match still running. Frame count is the honest test: the bot reads the board about
        # once a second, so a run that produced only a handful of frames never watched a match, whatever the clock
        # or the banner said. (A true fast 3-crown is NOT detectable from duration alone - the crowns field is a
        # pixel count, not a crown count. That case needs the opponent tag to change between matches.)
        _frames = int(getattr(self, "_last_frames", 999) or 999)
        # ... unless the match logged a confirmed tower event: a stale result screen can never do that, and
        # the discarded 29-42 s matches on 12-19/12-20 (5-7 deploys, 20-33 frames) all had TOOK/LOST lines -
        # they were real fast losses (trophies moved), not stale reads. Keep the guard for screen-only reads.
        _tw = getattr(self, "_tw", None)
        _tw_events = bool(_tw and (getattr(_tw, "lost_at", None) or getattr(_tw, "taken_at", None)))
        if ((getattr(self, "_last_match_s", 99) < 45 and self.deploys <= 10) or _frames < 25) and not _tw_events:
            print(f"  [stale] {getattr(self, '_last_match_s', 0):.0f}s, {_frames} frames, "
                  f"{self.deploys} deploys - not a credible match; discarding (not a loss)")
            self._clear_result_screen()
            return None
        for _ in range(12):
            time.sleep(2.5)
            res, img = self.read_result()
            if res:
                res["strategy"] = self.strategy.version
                res["deploys"] = self.deploys
                res["deploy_attempts"] = self.deploy_attempts
                res["deploy_rejections"] = dict(self.deploy_rejections)
                res["low_conf_decisions"] = self.low_conf_decisions
                # Provenance: without these two fields a pooled number silently mixes builds and days, and the
                # 下一張 preview can never be scored against what actually happened next.
                res["build"] = BUILD
                res["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                _ls = getattr(self, "_last_state", None)
                res["next_card"] = (_ls.get("next_card") if isinstance(_ls, dict) else None)
                res["defends"] = self.defends
                res["log"] = log
                if videos:
                    res["videos"] = videos
                return res
        return None

    def _clear_result_screen(self):
        """Press 確定 / 再來一場 until we are back in the lobby. A stale result screen is what produced the
        1-deploy and 5-deploy "losses": the bot read the previous match's verdict as its own."""
        try:
            # snap() RETURNS the frame and saves it only as a side effect; passing the return value to ocr() is
            # what raised "expected str, bytes or os.PathLike object, not ndarray" and left the bot parked on the
            # result screen for whole matches (0 deploys, 100 % elixir leaked). Save, then OCR the path.
            self.snap("runs/stale.png")
            toks = ocr("runs/stale.png")
            for t in toks:
                if t["text"] in ("確定", "再來一場"):
                    x = int((t["x0"] + t["x1"]) / 2)
                    y = int((t["y0"] + t["y1"]) / 2)
                    # Runner has no .tap() - the old call raised AttributeError, was swallowed by the except
                    # below, and returned False, so a stale result screen was NEVER cleared. Same failure mode as
                    # the `st` NameError: an untested error path calling a method that does not exist.
                    self.ch.touch(0, x, y); time.sleep(0.05); self.ch.touch(1, x, y)
                    time.sleep(2.5)
                    return True
        except Exception as e:
            print(f"  [stale] could not clear: {e}")
        return False

    def run_series(self, n=3, max_s=200, max_matches=None):
        results = []
        streak = 0
        # One lobby read anchors the whole series. It is copied to every row rather than silently changing.
        self._our_trophies = self.read_lobby_trophies()
        for _ in range(max_matches or n * 2):
            print(f"\n=== match {len(results)+1} (strategy v{self.strategy.version}) ===")
            res = self.run_once(max_s)
            if not res:
                print("  no result detected; retrying")
                continue
            results.append(res)
            streak = streak + 1 if res["verdict"] == "win" else 0
            print(f"  RESULT: {res['verdict']}  ({res.get('basis')}, trophy {res.get('trophy_delta')})"
                  f"  deploys={res['deploys']} defends={res['defends']}  attempts={res.get('deploy_attempts')} "
                  f" streak={streak}")
            # Run-level signal, not a mystery. Block 46: wins averaged 10 defends, losses 6, and 6 of 9 losses
            # finished with our tower HP at 0. A full match the bot spent 3 minutes in and defended fewer than
            # 8 times is a defence failure, and the log should say so at the moment it happens instead of
            # leaving it to be inferred from a loss.
            _dur = float(getattr(self, "_last_match_s", 0.0) or 0.0)
            if _dur >= 120 and res["defends"] < 8:
                print(f"  [!] defence-starved: {res['defends']} defends in {_dur:.0f}s "
                      f"(threshold 8) - the threat gate is not winning the priority race")
            res["duration_s"] = round(_dur, 1)          # so a starved match is visible in results.jsonl
            res["opp_trophies"] = getattr(self, "_opp_trophies", None)
            # Our rating AT THE START of this match, not the series anchor. Copying the series-start number onto
            # every row froze it at 720 while it actually fell to ~620, so the strength report compared opponents
            # against a rating we no longer had and every loss looked worse than it was.
            res["our_trophies"] = getattr(self, "_our_trophies", None)
            res["our_trophies_source"] = "lobby_tracked" if res["our_trophies"] is not None else None
            _row = {k: v for k, v in res.items() if k != "log"}
            # crowns are the honest damage measure; "gold ours/theirs" is a crown-pixel count, not damage
            try:
                _row["crowns_ours"] = self.crowns(res.get("banner_y"))[0] if hasattr(self, "crowns") else None
            except Exception:
                pass
            _append_jsonl(RESULT_LOG, _row)
            # advance the tracked rating by the delta this match actually produced (0 when unreadable)
            _d = res.get("trophy_delta")
            try:
                _dv = int(str(_d).replace("+", "")) if _d is not None else 0
                if abs(_dv) <= 100 and getattr(self, "_our_trophies", None) is not None:
                    self._our_trophies += _dv
            except (TypeError, ValueError):
                pass
            self.deploys = self.defends = 0
            self.place_n = self.place_unseen = self.place_lane = self.place_depth = 0
            self.place_err = []
            self.place_raw = []
            self.ind_n = self.ind_miss = 0
            self.ind_err = []
            self.ind_before = []
            self.ind_shift = []
            self.deploy_attempts = 0      # per-match: the summary was reporting a cumulative count (20,41,80,102,130)
            self.deploy_rejections = {"card_rest": 0, "slot_rest": 0, "learned_floor": 0,
                                      "slot_floor": 0, "affordability_margin": 0,
                                      "selection_failed": 0}
            self.low_conf_decisions = 0
            self._slot_need.clear()
            self._slot_rest.clear()
            self.elix_gen = self.elix_spent = self.elix_leak = 0.0
            self._elix_last = None
            self._elix_t = None
            self.played_by = {"hand": 0, "elixir": 0, "retried": 0, "gaveup": 0, "unknown": 0, "unaffordable": 0}
            # A new match must not inherit the previous one's pending deploy: the first frame of the next match
            # used to be able to "verify" the last match's card, counting a play that never happened.
            self._pending = None
            self._pre_elixir = None
            self._slot_used = {}
            self._slot_failed = {}
            self._card_rest = {}
            self._fails = {}
            # _name_need is deliberately NOT reset: a card's real cost does not change between matches, so
            # what one game learned about a refused slot stays useful in the next.
            if streak >= n:
                print(f"\n*** {n} consecutive wins ***")
                break
        return results


def _append_jsonl(path, obj):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


# --- campaign (Chaos Trials) match logging -----------------------------------------------------
# The campaign scores gold, pays gift tokens and inserts a draft between battles. A campaign row therefore
# carries fields the ladder row has no place for: the stage number, gold ours/theirs, tokens paid and the
# event option taken. The same row is appended to runs/results.jsonl and printed as one `CAMPAIGN:` line so the
# daily .out log picks it up as well.

def build_campaign_row(res, stage, event_choice, build=None, ts=None):
    """Pure row builder for one campaign match (tested without a device)."""
    toks = res.get("tokens")
    texts = [t.get("text") if isinstance(t, dict) else t for t in toks] if isinstance(toks, list) else []
    paid = res.get("tokens_paid")
    if paid is None:
        paid = meta_mod.tokens_from_result(texts)
    gold_ours = res.get("gold_ours", res.get("gold_bottom"))
    gold_theirs = res.get("gold_theirs", res.get("gold_top"))
    return {
        "mode": "campaign",
        "stage": stage,
        "verdict": res.get("verdict"),
        "basis": res.get("basis"),
        "gold_ours": gold_ours,
        "gold_theirs": gold_theirs,
        "tokens": paid,
        "event_choice": event_choice if event_choice is not None else "none",
        "deploys": res.get("deploys"),
        "defends": res.get("defends"),
        "duration_s": res.get("duration_s"),
        "strategy": res.get("strategy"),
        "build": build if build is not None else BUILD,
        "ts": ts or time.strftime("%Y-%m-%dT%H:%M:%S"),
    }


def campaign_log_line(row):
    """One parseable line per campaign match for the day log."""
    return (f"  CAMPAIGN: stage={row.get('stage')} gold ours={row.get('gold_ours')} "
            f"theirs={row.get('gold_theirs')} tokens={row.get('tokens')} "
            f"event={row.get('event_choice')} verdict={row.get('verdict')}")
