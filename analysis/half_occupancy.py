"""Per-frame unit occupancy in each half, with static suppression of scenery.

A bar that sits in the same 10x8 px bin for >35% of the match is trim/decoration, not a troop.
Prints: fraction of frames with >=1 enemy troop in our half, >=1 of ours in their half,
and the biggest sustainable enemy count.
"""
import glob
import os
import statistics
import sys
from collections import Counter

import numpy as np
from PIL import Image
from scipy import ndimage

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RIVER = 560
TOP = 265
BOT = 1010


def bars(img):
    a = img.astype(np.int32)
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    out = []
    for side, m in (("enemy", (R > 130) & (R - G > 60) & (R - B > 55)),
                    ("ours", (B > 120) & (B - R > 55) & (B - G > 20))):
        mm = np.zeros_like(m)
        mm[TOP:BOT] = m[TOP:BOT]
        lab, _ = ndimage.label(mm)
        for sl in ndimage.find_objects(lab):
            if sl is None:
                continue
            h = sl[0].stop - sl[0].start
            w = sl[1].stop - sl[1].start
            if 4 <= h <= 15 and 20 <= w <= 110 and w / max(h, 1) >= 2.5:
                y = (sl[0].start + sl[0].stop) // 2
                x = (sl[1].start + sl[1].stop) // 2
                out.append((side, x, y, w))
    return out


def main(tag):
    files = sorted(glob.glob(os.path.join(BASE, "runs/frames", tag, "*.jpg")))
    frames = [bars(np.array(Image.open(p).convert("RGB"))) for p in files]
    cnt = Counter()
    for fr in frames:
        for side, x, y, w in fr:
            cnt[(side, x // 10, y // 8)] += 1
    n = len(frames)
    scenery = {k for k, c in cnt.items() if c > 0.35 * n}

    def keep(side, x, y):
        return (side, x // 10, y // 8) not in scenery

    enemy_oh, ours_th, deep = [], [], []
    for fr in frames:
        e = [b for b in fr if b[0] == "enemy" and b[2] > RIVER and keep(*b[:3])]
        o = [b for b in fr if b[0] == "ours" and b[2] < RIVER and keep(*b[:3])]
        enemy_oh.append(len(e))
        ours_th.append(len(o))
        deep.append(max([b[2] for b in e], default=RIVER))
    print(f"{tag}: {n} frames  scenery bins {len(scenery)}")
    print(f"  enemy troops in our half : frames>0 {100*sum(1 for v in enemy_oh if v)/n:5.0f}%  "
          f"mean {statistics.mean(enemy_oh):.2f}  p90 {sorted(enemy_oh)[int(.9*n)]}  max {max(enemy_oh)}")
    print(f"  OUR troops in their half : frames>0 {100*sum(1 for v in ours_th if v)/n:5.0f}%  "
          f"mean {statistics.mean(ours_th):.2f}  p90 {sorted(ours_th)[int(.9*n)]}  max {max(ours_th)}")
    print(f"  deepest enemy y (>560 = our side, 1010 = our king): median {statistics.median(deep):.0f}")
    return enemy_oh, ours_th


if __name__ == "__main__":
    for t in (sys.argv[1:] or ["080015", "080406", "080728", "081235", "081558"]):
        main(t)
