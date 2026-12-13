"""Correlation matching on edges, instead of colour histograms or a synthetic-trained CNN.

The in-game tile is the SAME artwork the asset file holds, only rescaled, level-badged and sometimes greyed. Colour
histograms throw that structure away (93% of tiles "matched" Fireball); a CNN trained on synthetic renders never saw
the real capture (65% of frames came out as impossible hands). Normalised cross-correlation on gradient magnitude
keeps the structure and ignores the two nuisances that actually vary - overall brightness and colour, which is
exactly what "greyed" changes.

    python tools/ncc_hand_reader.py --frames /tmp/cra-daily/runs/frames
"""
import argparse
import glob
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, ".")
from autoplay.senses import Senses

SLOTS = [(256, 1190), (396, 1190), (540, 1190), (676, 1190)]
HW, TOP, BOT = 70, 62, 34
ART_BOX = (0.04, 0.05, 0.78, 0.95)          # top, left, bottom, right as fractions - same box the matcher uses


def edge(img):
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY) if img.ndim == 3 else img
    g = cv2.resize(g, (64, 64), interpolation=cv2.INTER_AREA)
    g = cv2.GaussianBlur(g, (3, 3), 0)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    m = cv2.magnitude(gx, gy)
    return (m - m.mean()) / (m.std() + 1e-6)


def art_of(img):
    h, w = img.shape[:2]
    t, l, b, r = ART_BOX
    return img[int(h * t):int(h * b), int(w * l):int(w * r)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="/tmp/cra-daily/runs/frames")
    ap.add_argument("--deck", default="spear-giant")
    ap.add_argument("--limit", type=int, default=600)
    a = ap.parse_args()

    cards = json.load(open("data/decks.json"))["decks"][a.deck]["cards"]
    tpl = []
    for n in cards:
        slug = n.lower().replace(" ", "-").replace(".", "").replace("é", "e")
        art = np.asarray(Image.open(f"data/card_assets_150/{slug}.png").convert("RGB"))
        tpl.append(edge(art_of(art)))
    T = np.stack(tpl)                                   # 8 x 64 x 64

    senses = Senses()
    files = sorted(glob.glob(os.path.join(a.frames, "**", "*.jpg"), recursive=True))[:a.limit]
    dup = total = 0
    from collections import Counter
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
            e = edge(art_of(img[cy - TOP:cy + BOT, cx - HW:cx + HW]))
            for c in range(len(cards)):
                score[s, c] = float((e * T[c]).mean())      # correlation of normalised gradient maps
        raw = score.argmax(1)
        if len(set(raw.tolist())) < 4:
            dup += 1
        total += 1
        mix.update(cards[i] for i in raw)
        srt = np.sort(score, 1)
        margins.append(float(np.mean(srt[:, -1] - srt[:, -2])))     # top1 - top2 confidence

        rows, cols = linear_sum_assignment(-score)
        con = cols[rows.argsort()]
        if prev is not None and el is not None and prev[0] is not None and abs(el - prev[0]) < 0.15:
            flat_pairs += 1
            flat_changes += sum(1 for p, q in zip(con, prev[1]) if p != q)
        prev = (el, con)

    print(f"{total} frames, deck {a.deck}")
    print(f"impossible hands (duplicate card) under raw argmax: {dup} = {100 * dup / max(total, 1):.1f}%")
    n = sum(mix.values())
    print("raw mix:", [(k, f"{100 * v / n:.0f}%") for k, v in mix.most_common(8)])
    print(f"mean top1-top2 margin {np.mean(margins):.3f}  (p10 {np.percentile(margins, 10):.3f})")
    print(f"no-play frame pairs: identity changed on {flat_changes}/{flat_pairs * 4} slots = "
          f"{100 * flat_changes / max(flat_pairs * 4, 1):.1f}%  (target ~0%)")


if __name__ == "__main__":
    main()
