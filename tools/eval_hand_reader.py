"""Measure how well the hand reader identifies real battle hands.

Two different questions, deliberately kept apart:

  VALIDITY  - a deck holds one copy of each card, so a real hand shows four DISTINCT names (a duplicate is
              provably a misread).
  AMBIGUITY - the gap between the best and second-best injective assignment. A frame whose best hand scores 0.5
              out of 4.0 with a runner-up at 0.45 is a coin flip, and is reported as such instead of being
              dressed up as a correct read.

There is no ground-truth label set for these frames, so ACCURACY is not measured here; 'assignment valid' is a
property of the injective decoder, not evidence that the names are right.

    python tools/eval_hand_reader.py                     # 12 committed frames under docs/evidence/hand_eval
    python tools/eval_hand_reader.py --frames DIR

The frames live in docs/evidence/hand_eval so the numbers in docs/HAND-READER.md can be reproduced; ~1.5 MB
total, which is why they are the one recorded artefact kept in git.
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
AMB_GAP = 0.15


def valid(names):
    return len(set(names)) == 4


def read_hist(img, tpl, centres, cy=CY, hw=HW, hh=HH):
    """Per-slot argmax - the OLD behaviour, kept as the comparison arm."""
    return [cards_hist.match(img, tpl, cx, cy, hw, hh)[0][1] for cx in centres]


def read_ncc(img, tpl, centres, cy=CY):
    return [r[0] for r in cards.identify(img, tpl, list(centres), cy)]


def read_assignment(img, tpl, centres, cy=CY, hw=HW, hh=HH):
    """Injective decoding plus the frame's own confidence - the CURRENT behaviour."""
    S = cards_hist.score_matrix(img, tpl, centres, cy, hw, hh)
    idx, total, second = cards_hist.assign(S)
    gap = None if second != second else round(float(total - second), 3)
    return [tpl[j][0] for j in idx], round(float(total), 3), gap


def sweep_hist(imgs, tpl, centres):
    best = (0, 0, CY)
    for dx in range(-60, 61, 10):
        for cy in range(1150, 1231, 10):
            n = sum(valid(read_hist(i, tpl, [c + dx for c in centres], cy)) for i in imgs)
            if n > best[0]:
                best = (n, dx, cy)
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default=os.path.join(ROOT, "docs", "evidence", "hand_eval"))
    a = ap.parse_args()
    files = sorted(glob.glob(os.path.join(a.frames, "*.jpg")))
    if not files:
        print(f"no frames in {a.frames}")
        return 1
    imgs = [Image.open(f).convert("RGB") for f in files]
    deck_png = os.path.join(ROOT, "autoplay", "deck1.png")
    tpl_hist = cards_hist.build(deck_png)
    tpl_ncc = [(t["name"], t["cost"], np.array(t["vec"]))
               for t in cards.build(deck_png, os.path.join(ROOT, "runs", "_tpl_eval.json"))]

    print(f"{len(imgs)} frames from {a.frames}\n")
    print(f"{'geometry':<26} {'argmax valid':>13} {'assignment valid':>17} {'ambiguous':>10}")
    for label, centres in GEOM.items():
        am = sum(valid(read_hist(i, tpl_hist, centres)) for i in imgs)
        rows = [read_assignment(i, tpl_hist, centres) for i in imgs]
        asg = sum(valid(n) for n, _, _ in rows)
        amb = sum(1 for _, _, g in rows if g is not None and g < AMB_GAP)
        print(f"{label:<26} {am:>9}/{len(imgs)} {asg:>13}/{len(imgs)} {amb:>7}/{len(imgs)}")

    print("\nper-frame assignment (score out of 4.0, gap to the runner-up hand):")
    for f, i in zip(files, imgs):
        names, total, gap = read_assignment(i, tpl_hist, GEOM["current 256/396/540/676"])
        flag = "AMBIGUOUS" if (gap is not None and gap < AMB_GAP) else ""
        print(f"  {os.path.basename(f):<18} score={total:>5} gap={'n/a' if gap is None else gap:>6} "
              f"{flag:<10} {names}")

    ncc = sum(valid(read_ncc(i, tpl_ncc, GEOM["current 256/396/540/676"])) for i in imgs)
    print(f"\ndeck-art NCC (independent arm), current geometry: {ncc}/{len(imgs)} valid")
    n, dx, cy = sweep_hist(imgs, tpl_hist, GEOM["current 256/396/540/676"])
    print(f"argmax geometry sweep: best {n}/{len(imgs)} at dx={dx:+d}, cy={cy}")
    print("\nNOTE: 'assignment valid' is guaranteed by the injective decoder. The ambiguity column is the honest\n"
          "      signal; no ground-truth labels exist for these frames, so accuracy is not measured here.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
