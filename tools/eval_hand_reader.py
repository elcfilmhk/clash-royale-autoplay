"""Measure how well each hand-identity approach reads real battle hands, under a given slot geometry.

The free correctness test: a deck holds one copy of each card, so a real hand shows four DISTINCT cards.
Any frame whose four slots do not resolve to four distinct names is provably misread - no ground-truth
labels needed, no matches spent.

    python tools/eval_hand_reader.py                # current geometry vs the old one
    python tools/eval_hand_reader.py --frames DIR

This exists because the earlier "1/12 valid hands" number was measured with the slot centres on the cards'
LEFT EDGES (200/340/480/620). Card centres are 256/396/540/676 (see autoplay/senses.py), so that number
described a mis-aimed crop, not the artwork. Re-run this after any geometry change.
"""
import argparse
import glob
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from autoplay import cards, cards_hist  # noqa: E402

GEOM = {
    "current 256/396/540/676": (256, 396, 540, 676),
    "old     200/340/480/620": (200, 340, 480, 620),
}
CY, HW, HH = 1190, 68, 78


def valid(names):
    return len(set(names)) == 4


def read_hist(img, tpl, centres, cy=CY, hw=HW, hh=HH):
    return [cards_hist.match(img, tpl, cx, cy, hw, hh)[0][1] for cx in centres]


def read_ncc(img, tpl, centres, cy=CY):
    return [r[0] for r in cards.identify(img, tpl, list(centres), cy)]


def sweep_hist(imgs, tpl, centres):
    """Best (dx, cy) for the histogram matcher, judged by valid frames."""
    best = (0, 0, CY)
    for dx in range(-60, 61, 10):
        for cy in range(1150, 1231, 10):
            n = sum(valid(read_hist(i, tpl, [c + dx for c in centres], cy)) for i in imgs)
            if n > best[0]:
                best = (n, dx, cy)
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default=os.path.join(ROOT, "shots", "hand_eval"))
    a = ap.parse_args()
    files = sorted(glob.glob(os.path.join(a.frames, "*.jpg")))
    if not files:
        print(f"no frames in {a.frames}")
        return 1
    imgs = [Image.open(f).convert("RGB") for f in files]
    deck_png = os.path.join(ROOT, "autoplay", "deck1.png")
    tpl_hist = cards_hist.build(deck_png)
    tpl_ncc = [(t["name"], t["cost"], np.array(t["vec"]))
               for t in cards.build(deck_png, os.path.join(ROOT, "shots", "_tpl_eval.json"))]

    print(f"{len(imgs)} frames from {a.frames}\n")
    print(f"{'geometry':<26} {'histogram':>10} {'deck-art NCC':>13}")
    for label, centres in GEOM.items():
        h = sum(valid(read_hist(i, tpl_hist, centres)) for i in imgs)
        n = sum(valid(read_ncc(i, tpl_ncc, centres)) for i in imgs)
        print(f"{label:<26} {h:>7}/{len(imgs)} {n:>10}/{len(imgs)}")

    print("\nbest geometry sweep for the histogram matcher (current centres):")
    n, dx, cy = sweep_hist(imgs, tpl_hist, GEOM["current 256/396/540/676"])
    print(f"   {n}/{len(imgs)} valid at dx={dx:+d}, cy={cy}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
