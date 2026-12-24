"""Battle sensing: elixir, hand identity, and *moving* HP bars (units) vs static UI.

Static suppression: a bar that keeps reappearing at the same quantised position is tower/UI trim, not a
unit. Units move, so their quantised position changes every frame.
"""
import os
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

from .cards_hist import assign, build_art, build_art_from, score_matrix_art, slot_margins

Y0, Y1 = 120, 1080     # includes the enemy tower bars (~y150-200); HUD (>1080) excluded
UNIT_Y0 = 260          # a *unit* bar must be below this (above it are enemy tower bars)
UNIT_Y1 = 1030         # and above this: the king tower bar sits at y~1077 and was being read as a unit,
                       # which produced an impossible "land" point (397,1077) on card after card and made
                       # the placement audit look like 7 tiles of error when the cards were fine
OUR_HALF_Y = 700          # Compromise, measured. 770 ignored a massed push until it was nearly on the tower;
                          # 600 made "our half is clear" almost never true, which silently disabled the Giant
                          # push and took the record from 42% (blocks 1-6) to 24% (blocks 7-14). 700 keeps the
                          # extra warning without starving the attack.

# --- towers are not bars ---------------------------------------------------------------------------
# The bar detector returns an HP bar for every troop too. Filtering "any bar wider than 6 px below y=300" counted
# enemy units as enemy towers: the live block logged `[towers] start ours=2 theirs=6`, six towers on a board that
# has three. Our side had NO width filter at all, so any friendly unit at y 780-900 was a "tower" (measured: unit
# bars 19-20 px, a real tower bar 83 px).
#
# Towers sit on fixed rows, so the y band does most of the work and the width floor removes the rest. Pure function
# so the classification can be tested without a screenshot - the previous version was only ever exercised on live
# frames, which is why it survived with an impossible count in the log.
def classify_towers(raw, bar_full=83, enemy_y_max=220, our_band=(815, 875), min_w=25, max_w_ratio=1.1):
    """Return (enemy_towers, our_towers) from raw bar detections, merged by proximity (wider bar wins)."""
    hi = int(bar_full * max_w_ratio)

    def bars(side, y0, y1):
        return [b for b in raw
                if b.get("side") == side and y0 <= float(b.get("y", 0)) <= y1
                and min_w <= float(b.get("w", 0)) <= hi]

    def merge(cands):
        out = []
        for b in sorted(cands, key=lambda b: -float(b.get("w", 0))):
            if any(abs(b["x"] - t["x"]) < 70 and abs(b["y"] - t["y"]) < 70 for t in out):
                continue
            out.append(b)
        return out

    # A side holds at most three towers (two princess + king), but the campaign HUD's HP number splits the bar into
    # fragments and the logs recorded theirs=4/5 (20 of 118 sense lines impossible). Clamp to 3: anything beyond that
    # is a fragment of a bar already counted, not another tower.
    return merge(bars("enemy", 0, enemy_y_max))[:3], merge(bars("ours", our_band[0], our_band[1]))[:2]
BAR_ROW = 1312
# Measured from the recorded battle frames, not from a tap sweep. Averaging 12 frames and profiling the
# card-body band (y 1150-1260) shows four bright plateaus separated by dark gaps at x = 320, 472, 616:
#   card 1 body x 200-312 (centre 256)   card 2 x 328-464 (centre 396)
#   card 3 body x 480-608 (centre 540)   card 4 x 624-716 (centre 676)
# and the card's vertical span is y 1112-1268. The earlier constants (200/340/480/620) were the cards' LEFT
# EDGES, so every crop and every tap sat half a card to the left - the reason hand reads were garbage.
# A tap sweep cannot find centres: any tap inside the card plays it, so it only tells you a card is there.
# Measured again 2026-12-13 from the pixels, not from the earlier plateau profile: the card boxes are
#   x 192-324 | 334-466 | 477-608 | 619-750   (pitch 142.25, not 140 -> slot 4 drifted 8.5 px)
#   y 1112-1275                                (163 tall, not 156)
# The old crop (hw 68, hh 78 at cy 1190) cut the BOTTOM 41% of every card off and then stretched what was left to a
# 0.876 aspect. Fixing the box alone moved the matcher's decision margin from 0.082 to 0.201 on the same tiles.
SLOTS = [(258, 1193), (400, 1193), (543, 1193), (685, 1193)]
HAND_HW, HAND_HH = 67, 82
# The 下一張 (next card) preview sits to the LEFT of the hand, in the same band. Reading it pins the head of the
# draw queue, which is what makes a deck-cycle tracker exact from the first play instead of the ninth: at match
# start the deck is shuffled, so cards 5-8 are unknown until the preview is read. It doubles as the resync signal
# after an unexpected event. Measured x ~95, same y as the hand slots.
PREVIEW_SLOT = (95, 1190)


def quant(x, y):
    return (int(x) // 12, int(y) // 8)

# --- bar classification (2026-12-24 sensing fix) ---------------------------------------------------
# Three defects measured on recorded clips (docs / loss-forensics-v727.md):
#  1. `h <= 3 -> tower` deleted a REAL troop bar at range: clip 064853 t=6 had the left-lane bar at
#     (175, 732, w=18, h=3). Narrow slivers are unit bars; only WIDE slivers are UI trim.
#  2. `still_there` turned any bar that did not move in one frame into a tower - and a troop hitting
#     a tower is stationary by design, so the defender on the tower dropped out of `threats`.
#  3. Static phantom bars from arena scenery (e.g. x=677 w=18) were fed in as first-frame units.
# A unit bar is < SPLIT_W px wide (towers are 25-90 px, the king bar >=110 px). Below the river
# (y >= OUR_HALF_Y) a narrow static bar is kept as a unit; above it, a static narrow bar is scenery.
SPLIT_W = 40
KING_W = 110


def classify_bars(raw, prev=(), our_half_y=OUR_HALF_Y, split_w=SPLIT_W, king_w=KING_W):
    """Split raw HP-bar detections into (units, towers). Pure function so it can be unit-tested.

    Narrow bars (w < split_w) are troop bars even when only 3 px tall or when they have not moved
    between frames (a troop attacking a tower stands still). Wide bars are towers / UI trim.
    """
    def twin(b):
        for p in prev:
            if p.get("side") == b.get("side") and abs(p["x"] - b["x"]) <= 10 and abs(p["y"] - b["y"]) <= 10:
                return True
        return False

    units, towers = [], []
    for b in raw:
        w, h, y = float(b.get("w", 0)), float(b.get("h", 0)), float(b.get("y", 0))
        if w >= king_w:
            towers.append(b)                          # king tower bar / wide trim
        elif h <= 3 and w >= split_w:
            towers.append(b)                          # wide 3 px sliver: UI trim
        elif h <= 3:
            units.append(b)                           # thin narrow bar: a real troop bar at range
        elif twin(b):
            if w < split_w and y >= our_half_y:
                units.append(b)                       # stationary attacker below the river is a threat
            else:
                towers.append(b)                      # scenery / tower bars / vfx
        else:
            units.append(b)
    return units, towers



class Senses:
    def __init__(self, deck_png=None, deck_names=None):
        import os
        if deck_names is not None:
            # Open vocabulary (campaign random decks): templates from the shipped card assets, no deck screen.
            self.tpl = build_art_from(list(deck_names))
        else:
            deck_png = deck_png or os.path.join(os.path.dirname(__file__), "deck1.png")
            self.tpl = build_art(deck_png)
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
        # Identity by ASSIGNMENT, not per-slot argmax. A deck holds one copy of each card, so a real hand can
        # never show the same card twice - but reading slots independently produces exactly that
        # ('Knight, Knight, Knight, Knight' in the probe logs), because a mis-scored slot collapses onto a
        # neighbour's card. Scoring every slot against every card and taking the best injective assignment
        # makes duplicates impossible by construction and keeps the whole deck's cost as a cross-check.
        centres = [cx for cx, _ in SLOTS]
        S = score_matrix_art(pil, self.tpl, centres, SLOTS[0][1], HAND_HW, HAND_HH)
        _pv = score_matrix_art(pil, self.tpl, [PREVIEW_SLOT[0]], PREVIEW_SLOT[1], HAND_HW, HAND_HH)
        _pj = int(np.argmax(_pv[0]))
        _pconf = float(_pv[0][_pj])
        _pmargin = float(_pconf - np.sort(_pv[0])[-2]) if len(_pv[0]) > 1 else _pconf
        self.next_card = {"name": self.tpl[_pj][0], "conf": round(_pconf, 2), "margin": round(_pmargin, 3)}
        idx, total, _second = assign(S)
        # The assignment runner-up usually swaps one card, so its total is almost identical even when all four
        # identities are right. Confidence instead sums each assigned card's lead over the best other card. A
        # real card crop separates from candidates on every component; a scrambled crop does not.
        margins = slot_margins(S, idx)
        _gap = round(sum(max(0.0, margin) for margin in margins), 3)
        self.hand_score = round(float(total), 2)
        self.hand_gap = _gap
        self.hand_amb = bool(_gap is not None and _gap < 0.15)
        self.hand_scores = S
        hand = []
        for i, (cx, cy) in enumerate(SLOTS):
            j = idx[i]
            name, cost, _h = self.tpl[j]
            used_x = cx
            # Playability, straight from the pixels. Clash Royale greys a card out when the player cannot
            # afford it and leaves the slot blank for a few frames while the next card slides in. Tapping
            # either does nothing at all, with no feedback - which is exactly what the deploy logs showed.
            crop = img[cy - 45:cy + 45, max(0, used_x - 55):used_x + 55].astype(np.int16)
            sat = float((crop.max(axis=2) - crop.min(axis=2)).mean())
            val = float(crop.mean())
            # An EMPTY slot is a flat crown backplate, and the reader had no class for it: it was labelling those as
            # cards, which is where several "impossible duplicate hand" frames came from. Measured on live frames,
            # a real card has mean|Sobel| 52-76 and the backplate 4-5, so the gate is set well clear of both.
            _g = cv2.cvtColor(img[cy - HAND_HH:cy + HAND_HH, cx - HAND_HW:cx + HAND_HW], cv2.COLOR_RGB2GRAY)
            _sx = cv2.Sobel(_g, cv2.CV_32F, 1, 0, ksize=3)
            _sy = cv2.Sobel(_g, cv2.CV_32F, 0, 1, ksize=3)
            edge_energy = float(np.mean(np.hypot(_sx, _sy)))
            empty = edge_energy < float(os.environ.get("CRA_EMPTY_EDGE", 18.0))
            ready = (sat >= 26.0) and (val >= 55.0) and not empty
            # Per-slot ambiguity: how much this slot's chosen card beats the best OTHER card for that slot.
            # The frame-global flag made the engine's "prefer confident cards" filter inert.
            _slot_margin = margins[i]
            hand.append({"slot": i + 1, "name": "EMPTY" if empty else name, "cost": 0 if empty else int(cost),
                         "x": used_x, "y": cy, "empty": bool(empty), "edge": round(edge_energy, 1),
                         "conf": round(float(S[i, j]), 2), "margin": round(_slot_margin, 3),
                         "amb": bool(_slot_margin < float(os.environ.get("CRA_AMB_MARGIN", 0.12))),
                         "sat": round(sat, 1), "val": round(val, 1), "ready": ready})

        # bars
        raw = self._bars(img)
        self.frames += 1
        units, towers = classify_bars(raw, self.prev)
        self.prev = raw

        units = [u for u in units if UNIT_Y0 <= u["y"] <= UNIT_Y1]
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

        # --- track units across frames; a river crossing away from a bridge means AIR ---
        BRIDGES = (215, 610)
        new_enemy = []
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
                if ((u["x"] - t.get("ox", u["x"])) ** 2 + (u["y"] - t.get("oy", u["y"])) ** 2) ** 0.5 > 25:
                    t["moved"] = True
                u["air"] = t.get("air")
                u["seen"] = t["seen"]
                u["moved"] = bool(t.get("moved"))
            else:
                self.tracks.append({"id": self._next_id, "x": u["x"], "y": u["y"], "side": u["side"],
                                    "air": None, "crossed": False, "seen": 1,
                                    "ox": u["x"], "oy": u["y"], "moved": False,
                                    "name": u.get("name")})
                self._next_id += 1
                u["air"] = None
                u["seen"] = 1
                u["moved"] = False
                # a NEW enemy track = one card he played: hand this to the opponent model, which counts
                # each unit once (frames would otherwise count the same body dozens of times).
                if u["side"] == "enemy":
                    new_enemy.append(dict(u))
        self.tracks = [t for t in self.tracks if abs(t["y"] - 800) < 400][-40:]

        enemies = [u for u in units if u["side"] == "enemy"]

        # a blob that has sat in the same place for 8 frames and never moved >25 px is scenery (the
        # static phantom bars); a troop that reached the tower has moved and stays in `enemies`.
        units = [u for u in units if not (u.get("seen", 1) >= 8 and not u.get("moved"))]
        enemies = [u for u in units if u["side"] == "enemy"]
        threats = [u for u in enemies if u["y"] > OUR_HALF_Y and u.get("moved", True)]
        # A damaged tower has a SHORTER bar, so a "w >= 40" filter deletes exactly the towers worth finishing:
        # at 83 px full, 40 px is already half health and 25 px is a tower one spell from falling. Keep any bar
        # wide enough to be a bar (>=6 px) and let the strategy decide what is damaged.
        # A princess tower produces several bar-like detections (bar, body edge, and sometimes a stray), so the
        # raw list can hold four "towers" when the board has three - measured on a recorded frame: (556,165,33),
        # (612,184,88), (215,188,83), (595,252,37), where 88 px exceeds the 83 px full bar. That made FINISH spells
        # fire four times in one match and score zero crowns, because it aimed at a phantom "wounded" tower.
        # Keep plausible bars only, then merge detections whose centres are close, preferring the wider (truer) bar.
        enemy_towers, our_towers = classify_towers(
            raw, bar_full=int(getattr(self, "tower_bar_full", 83)))
        return {"elixir": elix, "elixir_conf": elix_conf, "hand": hand, "enemy_units": enemies,
                "new_enemy": new_enemy,
                "threats": threats, "towers": towers, "all_units": units,
                "enemy_towers": enemy_towers, "our_towers": our_towers,
                "next_card": getattr(self, "next_card", None)}
