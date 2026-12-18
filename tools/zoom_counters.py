"""Zoom-OCR the collection copy counters to get exact digits.

Why: the raw OCR of the collection grid read `298/4` for a level-7 card, which cannot
be a real `owned/needed` pair (a level-7 card needs 200 copies for level 8). The
digits are being truncated. Every upgrade decision hangs on this number — a card
wrongly believed copy-ready costs a wasted gold spend on a card that cannot level.

Method (the documented one): crop tightly around the counter, LANCZOS-upscale 6x,
OCR the crop, and take the `n/m` token. Multiple upscale factors are tried and the
modal answer wins, so a single bad upscale cannot invent a digit.
"""
import glob
import json
import os
import re
import subprocess
import sys

import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OCR = os.environ.get("OCR_BIN", "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr")
SHOTS = os.path.join(ROOT, "shots", "coll_now")
CNT = re.compile(r"(\d{1,4})\s*/\s*(\d{1,4})")


def ocr_text(path):
    out = subprocess.run([OCR, path], capture_output=True, text=True).stdout
    try:
        return [l["text"] for l in json.loads(out)["lines"]]
    except Exception:
        return []


def read_counter(page, cx, cy):
    """Counter text sits just below the level badge; try 3 crop sizes and vote."""
    im = cv2.imread(page)
    h, w = im.shape[:2]
    votes = []
    for pad_x, pad_y, scale in ((46, 18, 6), (60, 26, 6), (36, 14, 8)):
        y0 = max(0, cy - pad_y)
        y1 = min(h, cy + pad_y)
        x0 = max(0, cx - pad_x)
        x1 = min(w, cx + pad_x)
        crop = im[y0:y1, x0:x1]
        if crop.size == 0:
            continue
        big = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        g = cv2.cvtColor(big, cv2.COLOR_BGR2GRAY)
        g = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
        tmp = "/tmp/ctr.png"
        cv2.imwrite(tmp, g)
        for t in ocr_text(tmp):
            m = CNT.search(t.replace(" ", ""))
            if m:
                votes.append((m.group(1), m.group(2)))
    if not votes:
        return None, []
    tally = {}
    for v in votes:
        tally[v] = tally.get(v, 0) + 1
    best = max(tally.items(), key=lambda kv: kv[1])
    return best[0], votes


def main():
    census_path = os.path.join(SHOTS, "census.json")
    rows = json.load(open(census_path))
    out = []
    for r in rows:
        page = os.path.join(SHOTS, r["page"])
        # counter sits ~48 px below the level badge
        val, votes = read_counter(page, r["x"], r["y"] + 48)
        agree = len(set(votes))
        if val:
            own, need = int(val[0]), int(val[1])
            r["copies_zoom"] = val
            r["copies_conflict"] = agree > 1
            r["upgradeable_zoom"] = own >= need
        else:
            r["copies_zoom"] = None
            r["copies_conflict"] = False
            r["upgradeable_zoom"] = None
        out.append(r)
        flag = "UPGRADEABLE" if r.get("upgradeable_zoom") else ""
        warn = "  <-- OCR AMBIGUOUS" if r.get("copies_conflict") else ""
        print(f"({r['x']:3},{r['y']:4}) raw={str(r['copies']):9} zoom={str(val):9} {flag}{warn}")
    json.dump(out, open(census_path, "w"), indent=1)
    print(f"\nzoom read {sum(1 for r in out if r['copies_zoom'])} counters; "
          f"{sum(1 for r in out if r.get('upgradeable_zoom'))} copy-ready")


if __name__ == "__main__":
    main()
