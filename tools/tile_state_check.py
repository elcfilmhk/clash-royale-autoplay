"""Quantify the two things that decide whether these tiles can train a CNN: greyed/lit balance and what the
near-duplicate pairs actually are (a card seen both lit and unaffordable is GOOD data; the same image twice is not).
"""
import csv

import cv2
import numpy as np
from PIL import Image

COLS, PER_PAGE, TILE_W, TILE_H, PAD, ROW_H = 10, 50, 120, 137, 8, 167


def load(csv_path, pages):
    rows = list(csv.DictReader(open(csv_path)))
    imgs = [Image.open(p).convert("RGB") for p in pages]
    out = []
    for i in range(len(rows)):
        r, c = divmod(i % PER_PAGE, COLS)
        x, y = PAD + c * (TILE_W + 8), PAD + r * ROW_H
        out.append(np.asarray(imgs[i // PER_PAGE].crop((x, y, x + TILE_W, y + TILE_H))))
    return rows, out


def sat(t):
    hsv = cv2.cvtColor(t, cv2.COLOR_RGB2HSV)
    return float(hsv[:, :, 1].mean())


def hash64(a):
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    small = cv2.resize(g, (8, 8), interpolation=cv2.INTER_AREA).astype(np.float32)
    return (small > small.mean()).ravel()


rows, tiles = load("data/label_seed_A.csv", [f"shots/label_sheet_T{i}.png" for i in (1, 2, 3)])
s = [sat(t) for t in tiles]
s = np.array(s)
grey = s < 40
print(f"tiles {len(tiles)}  mean saturation {s.mean():.0f}")
print(f"greyed/unaffordable-looking (sat<40): {int(grey.sum())}   coloured: {int((~grey).sum())}")

H = np.stack([hash64(t) for t in tiles])
d = (H[:, None, :] != H[None, :, :]).sum(axis=2)
np.fill_diagonal(d, 99)
ii, jj = np.where(d < 3)
pairs = [(i, j) for i, j in zip(ii, jj) if i < j]
same_state = sum(1 for i, j in pairs if grey[i] == grey[j])
print(f"near-duplicate pairs {len(pairs)}: {same_state} within the same state "
      f"(redundant), {len(pairs) - same_state} across grey/lit (useful pairs)")
print("example same-state pairs:", pairs[:5])
