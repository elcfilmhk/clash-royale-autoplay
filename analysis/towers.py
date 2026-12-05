"""Read tower HP bars + elixir + enemy-in-our-half from the dumped ladder frames.

Frames are 800x1340, same coordinate space as autoplay/senses.py constants.
Princess tower bars: 80 px wide when undamaged.
  enemy  y ~ 193-215, windows x 160-275 (left) and 555-665 (right)
  ours   y ~ 828-846, same windows
"""
import csv
import glob
import os
import sys

import numpy as np
from PIL import Image

OUT = os.path.dirname(os.path.abspath(__file__))


def masks(img):
    a = img.astype(np.int32)
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    red = (R > 130) & (R - G > 60) & (R - B > 55)
    blue = (B > 120) & (B - R > 55) & (B - G > 20)
    pink = (R > 160) & (B > 120) & (G < 150) & (R - G > 55) & (B - G > 20)
    return red, blue, pink


def run_len(mask, y0, y1, x0, x1, gap=10):
    """Width of the coloured run inside a window, tolerant of small gaps (troop occlusion)."""
    band = mask[y0:y1, x0:x1]
    col = band.sum(axis=0) >= max(2, (y1 - y0) // 4)
    idx = np.where(col)[0]
    if len(idx) == 0:
        return 0
    # longest run allowing gaps up to `gap`
    best = 0
    start = idx[0]
    prev = idx[0]
    for i in idx[1:]:
        if i - prev > gap:
            best = max(best, prev - start + 1)
            start = i
        prev = i
    best = max(best, prev - start + 1)
    return int(best)


def elixir(pink):
    # elixir row: widest pink horizontal run in the bottom HUD band
    best = (0, None)
    for y in range(1290, 1340):
        cols = np.where(pink[y])[0]
        if len(cols) > 60:
            r = float(np.percentile(cols, 99.0))
            if len(cols) > best[0]:
                best = (len(cols), (r - 85) / 666 * 10)
    v = best[1]
    if v is None:
        return None
    return round(max(0.0, min(10.0, v)), 2)


def unit_bars(red, blue):
    """Coarse: counts of enemy/our bar-like components below the river (our half)."""
    from scipy import ndimage
    out = {"enemy_our_half": 0, "enemy_units": 0, "our_units": 0,
           "deepest_enemy_y": None}
    for name, mask in (("enemy", red), ("our", blue)):
        m = np.zeros_like(mask)
        m[260:1080] = mask[260:1080]
        lab, n = ndimage.label(m)
        for sl in ndimage.find_objects(lab):
            if sl is None:
                continue
            h = sl[0].stop - sl[0].start
            w = sl[1].stop - sl[1].start
            if 3 <= h <= 18 and 18 <= w <= 200 and w / max(h, 1) >= 2.5:
                y = (sl[0].start + sl[0].stop) // 2
                if name == "enemy":
                    out["enemy_units"] += 1
                    if y > 700:
                        out["enemy_our_half"] += 1
                        if out["deepest_enemy_y"] is None or y > out["deepest_enemy_y"]:
                            out["deepest_enemy_y"] = y
                else:
                    out["our_units"] += 1
    return out


def main():
    dirs = sorted(d for d in glob.glob(os.path.join(os.path.dirname(OUT), "runs/frames/*"))
                  if len(glob.glob(os.path.join(d, "*.jpg"))) > 100)
    for d in dirs:
        tag = os.path.basename(d)
        rows = []
        files = sorted(glob.glob(os.path.join(d, "*.jpg")))
        for i, p in enumerate(files):
            img = np.array(Image.open(p).convert("RGB"))
            red, blue, pink = masks(img)
            ub = unit_bars(red, blue)
            rows.append([i,
                         run_len(blue, 826, 848, 160, 280), run_len(blue, 826, 848, 550, 670),
                         run_len(red, 192, 216, 160, 280), run_len(red, 192, 216, 550, 670),
                         elixir(pink), ub["enemy_units"], ub["enemy_our_half"],
                         ub["deepest_enemy_y"] or "", ub["our_units"]])
        out = os.path.join(OUT, f"towers-{tag}.csv")
        with open(out, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["frame", "our_L", "our_R", "their_L", "their_R", "elixir",
                        "enemy_units", "enemy_our_half", "deepest_enemy_y", "our_units"])
            w.writerows(rows)
        print(tag, len(rows), "->", out)


if __name__ == "__main__":
    main()
