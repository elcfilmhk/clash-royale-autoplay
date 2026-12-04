"""Battle sensing: elixir, hand identity, and *moving* HP bars (units) vs static UI.

Static suppression: a bar that keeps reappearing at the same quantised position is tower/UI trim, not a
unit. Units move, so their quantised position changes every frame.
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage

from .cards_hist import build as build_tpl, match

Y0, Y1 = 120, 1080     # includes the enemy tower bars (~y150-200); HUD (>1080) excluded
UNIT_Y0 = 260          # a *unit* bar must be below this (above it are enemy tower bars)
OUR_HALF_Y = 770          # below this = our side of the river (tower bars sit at y~838)
BAR_ROW = 1312
# Measured in a live battle by tools/calibrate_hand.py (tap sweep): the four hands sit 140 px apart at
# x = 200, 340, 480, 620. The old constants (272/414/556/698) were ~75 px right of every card, which is
# why taps landed on the gap or the neighbouring card and silently did nothing.
SLOTS = [(200, 1190), (340, 1190), (480, 1190), (620, 1190)]


def quant(x, y):
    return (int(x) // 12, int(y) // 8)


class Senses:
    def __init__(self, deck_png=None):
        import os
        deck_png = deck_png or os.path.join(os.path.dirname(__file__), "deck1.png")
        self.tpl = build_tpl(deck_png)
        self.prev = []          # bars from the previous frame (static suppression)
        self.tracks = []        # [{x,y,side,air,crossed}] survival across frames
        self._next_id = 0
        self.frames = 0

    # ---- raw bars -------------------------------------------------------
    @staticmethod
    def _bars(img):
        a = img.astype(np.int32)
        R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
        red = (R > 130) & (R - G > 60) & (R - B > 55)
        blue = (B > 120) & (B - R > 55) & (B - G > 20)
        out = []
        for name, mask in (("enemy", red), ("ours", blue)):
            m = np.zeros_like(mask)
            m[Y0:Y1] = mask[Y0:Y1]
            lab, n = ndimage.label(m)
            for sl in ndimage.find_objects(lab):
                if sl is None:
                    continue
                h = sl[0].stop - sl[0].start
                w = sl[1].stop - sl[1].start
                if 3 <= h <= 18 and 18 <= w <= 300 and w / max(h, 1) >= 2.5:
                    out.append({"side": name, "x": (sl[1].start + sl[1].stop) // 2,
                                "y": (sl[0].start + sl[0].stop) // 2, "w": w, "h": h})
        return out

    # ---- public ---------------------------------------------------------
    def read(self, img):
        a = img.astype(np.int32)
        R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]

        # elixir
        pink = (R > 160) & (B > 120) & (G < 150) & (R - G > 55) & (B - G > 20)
        elix = None
        elix_conf = 0.0
        for y in range(BAR_ROW - 5, BAR_ROW + 6):
            cols = np.where(pink[y])[0]
            if len(cols) > 100:
                right = float(np.percentile(cols, 99.0))
                left = float(np.percentile(cols, 1.0))
                elix = round(max(0.0, min(10.0, (right - 85) / 666 * 10)), 2)
                # how full and how continuous the filled part is: a guttering bar reads low confidence
                filled = float(len(cols)) / max(1.0, right - 85 + 1)
                elix_conf = round(max(0.0, min(1.0, filled)), 2)
                break

        # hand
        pil = Image.fromarray(img)
        hand = []
        for i, (cx, cy) in enumerate(SLOTS):
            # Per-slot calibration. Fixed slot centres drift with the UI (measured: best match for the
            # third card sat ~30 px left of the constant), and a mis-aimed tap plays the neighbouring card
            # or nothing at all - the deploy probe caught deploys whose elixir drop did not match the card.
            # Fixed centres (measured by tapping, see tools/calibrate_hand.py). A per-slot sweep for the best
            # match was tried and REMOVED: each slot drifted independently, two slots could converge on the same
            # card and the hand then read 'Archers, Archers, Knight, Minions' - a hand no deck can hold.
            b, s = match(pil, self.tpl, cx, cy, 68, 78)
            used_x = cx
            # Playability, straight from the pixels. Clash Royale greys a card out when the player cannot
            # afford it and leaves the slot blank for a few frames while the next card slides in. Tapping
            # either does nothing at all, with no feedback - which is exactly what the deploy logs showed.
            crop = img[cy - 45:cy + 45, max(0, used_x - 55):used_x + 55].astype(np.int16)
            sat = float((crop.max(axis=2) - crop.min(axis=2)).mean())
            val = float(crop.mean())
            ready = (sat >= 26.0) and (val >= 55.0)
            hand.append({"slot": i + 1, "name": b[1], "cost": int(b[2]), "x": used_x, "y": cy,
                         "conf": round(b[0], 2), "margin": round(b[0] - s[0], 2),
                         "sat": round(sat, 1), "val": round(val, 1), "ready": ready})

        # bars
        raw = self._bars(img)
        self.frames += 1

        # A bar that had a near-identical twin in the PREVIOUS frame is scenery; units move.
        def still_there(b):
            for p in self.prev:
                if p["side"] == b["side"] and abs(p["x"] - b["x"]) <= 10 and abs(p["y"] - b["y"]) <= 10:
                    return True
            return False

        units, towers = [], []
        for b in raw:
            if b["w"] >= 110:                 # king tower bars are wide
                towers.append(b)
            elif b["h"] <= 3:                 # 3px slivers are UI trim, never a unit bar
                towers.append(b)
            elif still_there(b):
                towers.append(b)              # princess bars / fixed trim / vfx
            else:
                units.append(b)
        self.prev = raw

        units = [u for u in units if u["y"] >= UNIT_Y0]
        # --- track units across frames; a river crossing away from a bridge means AIR ---
        BRIDGES = (215, 610)
        for u in units:
            best = None
            for t in self.tracks:
                if t["side"] != u["side"]:
                    continue
                d = ((t["x"] - u["x"]) ** 2 + (t["y"] - u["y"]) ** 2) ** 0.5
                if d <= 80 and (best is None or d < best[0]):
                    best = (d, t)
            if best:
                t = best[1]
                if t["y"] < 705 <= u["y"] and not t["crossed"]:
                    t["crossed"] = True
                    t["air"] = min(abs(u["x"] - b) for b in BRIDGES) > 95
                t["x"], t["y"] = u["x"], u["y"]
                t["seen"] += 1
                u["air"] = t.get("air")
            else:
                self.tracks.append({"id": self._next_id, "x": u["x"], "y": u["y"], "side": u["side"],
                                    "air": None, "crossed": False, "seen": 1})
                self._next_id += 1
                u["air"] = None
        self.tracks = [t for t in self.tracks if abs(t["y"] - 800) < 400][-40:]

        enemies = [u for u in units if u["side"] == "enemy"]

        # Second opinion on enemy troops: the HP-bar detector is blind during real pushes (measured
        # 0-1 enemy units on frames containing a P.E.K.K.A), so an ONNX unit detector can add the ones
        # it missed. Opt-in: CRA_ONNX_UNITS=1.
        if os.environ.get("CRA_ONNX_UNITS") == "1":
            try:
                from . import onnx_units
                for e in onnx_units.enemy_units(img):
                    if any(abs(u["x"] - e["x"]) < 60 and abs(u["y"] - e["y"]) < 60 for u in enemies):
                        continue
                    enemies.append(e)
                    units.append(e)
            except Exception:
                pass

        threats = [u for u in enemies if u["y"] > OUR_HALF_Y]
        enemy_towers = [b for b in raw if b["side"] == "enemy" and b["y"] < 300 and b["w"] >= 40]
        our_towers = [b for b in raw if b["side"] == "ours" and 780 < b["y"] < 900]
        return {"elixir": elix, "elixir_conf": elix_conf, "hand": hand, "enemy_units": enemies,
                "threats": threats, "towers": towers, "all_units": units,
                "enemy_towers": enemy_towers, "our_towers": our_towers}
