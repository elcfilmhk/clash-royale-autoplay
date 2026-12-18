"""Are the labelled tiles actually usable as CNN training data? Measure, do not assume.

Checks, all on the tiles the sheets show (cropped from the sheet pages, so it is exactly what a labeller sees):
  1. geometry   - every tile must be the full card face, not a slice across a border (edge-completeness proxy)
  2. duplicates - perceptual-hash distance between all pairs; near-duplicates inflate a class without adding evidence
  3. sharpness  - Laplacian variance; video tiles are upscaled 68x80 -> 120x137, so blur is expected and matters
  4. signal     - k-means on art features: if 8 clusters come out balanced, the tiles carry identity; if one cluster
                  swallows everything, no CNN can learn from them
"""
import csv
import itertools

import cv2
import numpy as np
from PIL import Image
from sklearn.cluster import KMeans

COLS, PER_PAGE, TILE_W, TILE_H, PAD, ROW_H = 10, 50, 120, 137, 8, 167


def load(csv_path, pages):
    rows = list(csv.DictReader(open(csv_path)))
    imgs = [Image.open(p).convert("RGB") for p in pages]
    tiles = []
    for i in range(len(rows)):
        r, c = divmod(i % PER_PAGE, COLS)
        x, y = PAD + c * (TILE_W + 8), PAD + r * ROW_H
        tiles.append(np.asarray(imgs[i // PER_PAGE].crop((x, y, x + TILE_W, y + TILE_H))))
    return rows, tiles


def hash64(a):
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    small = cv2.resize(g, (8, 8), interpolation=cv2.INTER_AREA).astype(np.float32)
    return (small > small.mean()).ravel()


def main():
    A = load("data/label_seed_A.csv", [f"shots/label_sheet_T{i}.png" for i in (1, 2, 3)])
    rows, tiles = A
    print(f"Team A tiles: {len(tiles)}")

    # 1 geometry: a complete card face has art in the middle and a frame-like border; a misaligned crop shows either
    # a flat strip (slot background) or an off-centre mass. Proxy: interior vs border intensity difference.
    inner, border = [], []
    for t in tiles:
        g = cv2.cvtColor(t, cv2.COLOR_RGB2GRAY).astype(np.float32)
        h, w = g.shape
        b = np.concatenate([g[:4].ravel(), g[-4:].ravel(), g[:, :4].ravel(), g[:, -4:].ravel()])
        i = g[h // 6:h - h // 6, w // 6:w - w // 6]
        inner.append(float(i.std()))
        border.append(float(b.std()))
    print(f"interior std: median {np.median(inner):.1f}  min {min(inner):.1f}")
    print(f"border   std: median {np.median(border):.1f}  max {max(border):.1f}")

    # 2 duplicates
    H = np.stack([hash64(t) for t in tiles])
    d = (H[:, None, :] != H[None, :, :]).sum(axis=2)
    np.fill_diagonal(d, 99)
    pairs_lt3 = int(((d < 3).sum()) // 2)
    print(f"near-duplicate pairs (<=2 of 64 bits differ): {pairs_lt3} of {len(tiles) * (len(tiles) - 1) // 2}")

    # 3 sharpness
    lap = [float(cv2.Laplacian(cv2.cvtColor(t, cv2.COLOR_RGB2GRAY), cv2.CV_64F).var()) for t in tiles]
    print(f"laplacian variance: median {np.median(lap):.0f}  p10 {np.percentile(lap, 10):.0f}  "
          f"below 50 (blurry): {sum(1 for v in lap if v < 50)}")

    # 4 signal
    feats = []
    for t in tiles:
        a = cv2.resize(t, (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
        feats.append(a.ravel())
    km = KMeans(n_clusters=8, n_init=10, random_state=0).fit(np.stack(feats))
    sizes = np.bincount(km.labels_, minlength=8)
    print(f"k=8 cluster sizes: {sizes.tolist()}  largest share {sizes.max() / sizes.sum():.2f}")
    print("(8 balanced clusters = identity is present; one dominant cluster = nothing to learn)")


if __name__ == "__main__":
    main()
