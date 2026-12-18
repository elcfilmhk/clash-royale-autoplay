"""Aligned multi-scale template matching - the fair test that the last two attempts did not run.

separable_check.py shows the eight cards ARE distinguishable at hand-tile size: a nearest-neighbour on gradient maps of
tile-sized renders separates 16/16, and the closest pair only reaches 0.73 cosine. So the information survives; what
failed was alignment. The asset art is framed differently from the in-game tile (different crop, different zoom), and
both earlier attempts compared them at a fixed guess of that framing:

    synthetic CNN   65.2% impossible hands
    edge NCC        75.2%   <- fixed art box, no alignment search

This one searches: every card at seven scales, slid over the whole tile, best normalised cross-correlation wins.

    python tools/aligned_match.py --frames /tmp/cra-daily/runs/frames
"""
import argparse
import glob
import json
import os
import sys
from collections import Counter

import cv2
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, ".")
from autoplay.senses import Senses

SLOTS = [(256, 1190), (396, 1190), (540, 1190), (676, 1190)]
HW, TOP, BOT = 70, 62, 34
SCALES = np.linspace(0.55, 1.05, 7)


def edge(img):
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY) if img.ndim == 3 else img
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    return cv2.magnitude(gx, gy)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="/tmp/cra-daily/runs/frames")
    ap.add_argument("--deck", default="spear-giant")
    ap.add_argument("--limit", type=int, default=600)
    a = ap.parse_args()

    cards = json.load(open("data/decks.json"))["decks"][a.deck]["cards"]
    bases = []
    for n in cards:
        slug = n.lower().replace(" ", "-").replace(".", "").replace("é", "e")
        art = np.asarray(Image.open(f"data/card_assets_150/{slug}.png").convert("RGB"))
        h, w = art.shape[:2]
        t, l, b, r = 0.04, 0.05, 0.78, 0.95
        art = art[int(h * t):int(h * b), int(w * l):int(w * r)]
        bases.append(edge(art))

    senses = Senses()
    files = sorted(glob.glob(os.path.join(a.frames, "**", "*.jpg"), recursive=True))[:a.limit]
    dup = total = 0
    mix = Counter()
    prev = None
    flat_pairs = flat_changes = 0
    margins = []

    for f in files:
        img = np.asarray(Image.open(f).convert("RGB"))
        if img.shape[:2] != (1340, 800):
            continue
        el = senses.read(img).get("elixir")
        score = np.zeros((4, len(cards)), np.float32)
        for s, (cx, cy) in enumerate(SLOTS):
            tile = img[cy - TOP:cy + BOT, cx - HW:cx + HW]
            te = edge(tile)
            for c, b in enumerate(bases):
                best = -1.0
                for sc in SCALES:
                    th, tw = int(b.shape[0] * sc * 0.62), int(b.shape[1] * sc * 0.75)
                    if th < 12 or tw < 12 or th >= te.shape[0] or tw >= te.shape[1]:
                        continue
                    tpl = cv2.resize(b, (tw, th), interpolation=cv2.INTER_AREA)
                    res = cv2.matchTemplate(te, tpl, cv2.TM_CCOEFF_NORMED)
                    best = max(best, float(res.max()))
                score[s, c] = best
        raw = score.argmax(1)
        if len(set(raw.tolist())) < 4:
            dup += 1
        total += 1
        mix.update(cards[i] for i in raw)
        srt = np.sort(score, 1)
        margins.append(float(np.mean(srt[:, -1] - srt[:, -2])))

        rows, cols = linear_sum_assignment(-score)
        con = cols[rows.argsort()]
        if prev is not None and el is not None and prev[0] is not None and abs(el - prev[0]) < 0.15:
            flat_pairs += 1
            flat_changes += sum(1 for p, q in zip(con, prev[1]) if p != q)
        prev = (el, con)

    print(f"{total} frames, deck {a.deck}")
    print(f"impossible hands (duplicate) raw: {dup} = {100 * dup / max(total, 1):.1f}%")
    n = sum(mix.values())
    print("raw mix:", [(k, f"{100 * v / n:.0f}%") for k, v in mix.most_common(8)])
    print(f"mean top1-top2 margin {np.mean(margins):.3f} (p10 {np.percentile(margins, 10):.3f})")
    print(f"no-play pairs: changed on {flat_changes}/{flat_pairs * 4} slots = "
          f"{100 * flat_changes / max(flat_pairs * 4, 1):.1f}%")


if __name__ == "__main__":
    main()
