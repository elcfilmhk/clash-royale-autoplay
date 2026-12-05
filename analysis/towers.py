"""Read tower HP bars + elixir + enemy-in-our-half from the dumped ladder frames.

Frames are 800x1340, same coordinate space as autoplay/senses.py constants.
Princess tower bars: 83 px wide when undamaged, left edges at x=174 (left lane) / x=569 (right lane).
  enemy row  y ~ 192-204
  our   row  y ~ 828-846
A destroyed tower has no bar; troops standing on a bar occlude a few px (gap tolerance 3).
"""
import csv
import glob
import os

import numpy as np
from PIL import Image
from scipy import ndimage

OUT = os.path.dirname(os.path.abspath(__file__))
RIVER_Y = 560          # below this is our half (800x1340 frame)
ARENA_BOTTOM = 1075


def masks(img):
    a = img.astype(np.int32)
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    red = (R > 130) & (R - G > 60) & (R - B > 55)
    blue = (B > 120) & (B - R > 55) & (B - G > 20)
    pink = (R > 160) & (B > 120) & (G < 150) & (R - G > 55) & (B - G > 20)
    return red, blue, pink


def bar_width(mask, y0, y1, x_left):
    """Width of a tower HP bar anchored at x_left; 0 when the bar is gone."""
    band = mask[y0:y1, x_left - 8:x_left + 95]
    col = band.sum(axis=0) >= 3
    idx = np.where(col)[0]
    if len(idx) == 0:
        return 0
    if idx[0] > 12:            # nothing anchored at the bar's left edge -> not this tower's bar
        return 0
    end = idx[0]
    for i in idx[1:]:
        if i - end > 4:
            break
        end = i
    return int(end - idx[0] + 1)


def elixir(pink):
    best = (0, None)
    for y in range(1290, 1340):
        cols = np.where(pink[y])[0]
        if len(cols) > 60 and len(cols) > best[0]:
            r = float(np.percentile(cols, 99.0))
            best = (len(cols), (r - 85) / 666 * 10)
    v = best[1]
    return None if v is None else round(max(0.0, min(10.0, v)), 2)


def units(red, blue):
    out = {"enemy_units": 0, "enemy_our_half": 0, "deepest": None, "our_units": 0}
    for name, mask in (("enemy", red), ("our", blue)):
        m = np.zeros_like(mask)
        m[260:ARENA_BOTTOM] = mask[260:ARENA_BOTTOM]
        lab, _ = ndimage.label(m)
        for sl in ndimage.find_objects(lab):
            if sl is None:
                continue
            h = sl[0].stop - sl[0].start
            w = sl[1].stop - sl[1].start
            if 4 <= h <= 16 and 20 <= w <= 120 and w / max(h, 1) >= 2.5:
                y = (sl[0].start + sl[0].stop) // 2
                if name == "enemy":
                    out["enemy_units"] += 1
                    if y > RIVER_Y:
                        out["enemy_our_half"] += 1
                        out["deepest"] = y if out["deepest"] is None else max(out["deepest"], y)
                else:
                    out["our_units"] += 1
    return out


def main():
    base = os.path.dirname(OUT)
    dirs = sorted(d for d in glob.glob(os.path.join(base, "runs/frames/*"))
                  if len(glob.glob(os.path.join(d, "*.jpg"))) > 30)
    for d in dirs:
        tag = os.path.basename(d)
        rows = []
        for i, p in enumerate(sorted(glob.glob(os.path.join(d, "*.jpg")))):
            img = np.array(Image.open(p).convert("RGB"))
            red, blue, pink = masks(img)
            u = units(red, blue)
            rows.append([i,
                         bar_width(blue, 826, 850, 174), bar_width(blue, 826, 850, 569),
                         bar_width(red, 190, 206, 174), bar_width(red, 190, 206, 569),
                         elixir(pink), u["enemy_units"], u["enemy_our_half"],
                         u["deepest"] or "", u["our_units"]])
        out = os.path.join(OUT, f"towers-{tag}.csv")
        with open(out, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["frame", "our_L", "our_R", "their_L", "their_R", "elixir",
                        "enemy_units", "enemy_our_half", "deepest_enemy_y", "our_units"])
            w.writerows(rows)
        print(tag, len(rows), "->", os.path.basename(out))


if __name__ == "__main__":
    main()
