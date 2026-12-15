"""Live census of the Clash Royale collection (我的牌庫): identity + level + copies.

Why this exists
---------------
`data/collection.json` is a hand-reconciled snapshot (19/124 cards, 2026-12-12).
The live account now reads 26/124, so any upgrade plan built on that file plans
against fiction. The two readings that must not be guessed are:

  * **identity** — the grid shows art, not names. ORB matching against official
    RoyaleAPI card art names each tile (measured 60-140 good matches for the right
    card, 10-79 margin over the runner-up).
  * **copy counter** — `owned/needed`; a card is upgradable iff owned >= needed.
    The raw screen OCR truncates digits (a level-7 card read as `298/4`, which no
    upgrade table can contain), so the counter is re-read from a zoomed crop.

Self-calibration, not hardcoded geometry
-----------------------------------------
The collection grid and the deck grid crop card art differently, and a wrong crop
silently yields a wrong name. So every tile is cropped with several candidate
geometries and the ORB score picks the winner. A wrong card scores ~14-30 good
matches; the right card scores 60-140, so max-over-crops cannot invent a match.
"""
import glob
import json
import os
import re
import subprocess
import sys

import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from match_cards import descriptors, name_tile  # noqa: E402

OCR = os.environ.get("OCR_BIN", "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr")
SHOTS = os.path.join(ROOT, "shots", "coll_now")
TILES = os.path.join(ROOT, "shots", "coll_tiles")
LEV = re.compile(r"^(\d{1,2})\s*級$")
CNT = re.compile(r"(\d{1,4})\s*/\s*(\d{1,4})")

# candidate art-crop geometries around a level badge (top offset, bottom offset,
# half-width) — the collection screen frames a tile differently from the deck grid
GEOM = [(220, 40, 70), (170, 30, 60), (240, 60, 74), (140, 20, 52), (200, 30, 66)]
RIGHT_NAME = 60      # ORB good-match count that identifies a card
MIN_MARGIN = 10


def ocr_lines(path):
    out = subprocess.run([OCR, path], capture_output=True, text=True).stdout
    try:
        return json.loads(out)["lines"]
    except Exception:
        return []


def tokens(path):
    return [
        {"text": l["text"], "cx": round((l["x0"] + l["x1"]) / 2), "cy": round((l["y0"] + l["y1"]) / 2), "conf": l["conf"]}
        for l in ocr_lines(path) if l["conf"] >= 0.12
    ]


def best_identity(im, cx, cy, pool, tile_path):
    """Try several crop geometries; the highest ORB score identifies the card."""
    h, w = im.shape[:2]
    best = None
    for top, bot, half in GEOM:
        y0 = max(0, cy - top)
        y1 = min(h, cy - bot)
        x0 = max(0, cx - half)
        x1 = min(w, cx + half)
        if y1 - y0 < 40 or x1 - x0 < 30:
            continue
        art = im[y0:y1, x0:x1]
        tmp = "/tmp/geom.png"
        cv2.imwrite(tmp, art)
        sc = name_tile(tmp, pool, top=2)
        if not sc:
            continue
        margin = (sc[0][0] - sc[1][0]) if len(sc) > 1 else sc[0][0]
        if best is None or sc[0][0] > best["matches"]:
            best = {"name": sc[0][1], "matches": sc[0][0], "margin": margin,
                    "runner_up": sc[1][1] if len(sc) > 1 else None,
                    "geom": (top, bot, half)}
            cv2.imwrite(tile_path, art)
    return best


def read_counter(im, cx, cy):
    """Re-read the copy counter from a zoomed crop; vote over crop variants."""
    h, w = im.shape[:2]
    votes = []
    for pad_x, pad_y, scale in ((70, 22, 6), (55, 18, 7), (85, 26, 5)):
        y0 = max(0, cy - pad_y)
        y1 = min(h, cy + pad_y)
        x0 = max(0, cx - pad_x)
        x1 = min(w, cx + pad_x)
        crop = im[y0:y1, x0:x1]
        if crop.size == 0:
            continue
        big = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        for chan in (cv2.cvtColor(big, cv2.COLOR_BGR2GRAY), cv2.cvtColor(big, cv2.COLOR_BGR2GRAY)):
            g = cv2.threshold(chan, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
            cv2.imwrite("/tmp/ctr.png", g)
            for t in [x["text"] for x in ocr_lines("/tmp/ctr.png")]:
                m = CNT.search(t.replace(" ", ""))
                if m:
                    votes.append((m.group(1), m.group(2)))
    if not votes:
        return None, []
    tally = {}
    for v in votes:
        tally[v] = tally.get(v, 0) + 1
    best = max(tally.items(), key=lambda kv: kv[1])[0]
    return best, votes


def census(pages=None, pool=None):
    pool = pool or descriptors()
    pages = pages or sorted(glob.glob(os.path.join(SHOTS, "page*.png")))
    os.makedirs(TILES, exist_ok=True)
    rows = []
    for page in pages:
        toks = tokens(page)
        levels = [t for t in toks if LEV.match(t["text"].strip())]
        counts = [t for t in toks if CNT.match(t["text"].strip())]
        im = cv2.imread(page)
        if im is None:
            continue
        for i, lv in enumerate(sorted(levels, key=lambda t: (t["cy"], t["cx"]))):
            tile = os.path.join(TILES, f"{os.path.basename(page)[:-4]}_{i}_{lv['cx']}_{lv['cy']}.png")
            ident = best_identity(im, lv["cx"], lv["cy"], pool, tile)
            zoom, votes = read_counter(im, lv["cx"], lv["cy"] + 48)
            raw = None
            for c in counts:
                if c["cy"] > lv["cy"] - 4 and abs(c["cx"] - lv["cx"]) < 90:
                    if raw is None or c["cy"] < raw["cy"]:
                        raw = c
            row = dict(page=os.path.basename(page), x=lv["cx"], y=lv["cy"],
                       level=int(LEV.match(lv["text"].strip()).group(1)),
                       copies_raw=raw["text"] if raw else None,
                       copies=("%s/%s" % zoom) if zoom else None,
                       own=int(zoom[0]) if zoom else None, need=int(zoom[1]) if zoom else None,
                       upgradeable=bool(zoom and int(zoom[0]) >= int(zoom[1])),
                       name=ident["name"] if ident and ident["matches"] >= RIGHT_NAME else None,
                       matches=ident["matches"] if ident else 0,
                       margin=ident["margin"] if ident else 0,
                       runner_up=ident["runner_up"] if ident else None,
                       geom=ident["geom"] if ident else None,
                       votes=sorted(set(votes)))
            rows.append(row)
            print(f"{(row['name'] or '?'):16} L{row['level']:<2} raw={str(row['copies_raw']):9} "
                  f"zoom={str(row['copies']):9} {'UPGRADEABLE' if row['upgradeable'] else '':12} "
                  f"m={row['matches']:3} mg={row['margin']:3} ({lv['cx']},{lv['cy']})")
    with open(os.path.join(SHOTS, "census.json"), "w") as f:
        json.dump(rows, f, indent=1)
    return rows


if __name__ == "__main__":
    rows = census()
    named = [r for r in rows if r["name"]]
    print(f"\n{len(rows)} tiles, {len(named)} identified, "
          f"{sum(1 for r in rows if r['upgradeable'])} copy-ready")
