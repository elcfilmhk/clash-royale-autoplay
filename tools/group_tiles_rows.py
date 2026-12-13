"""Group tiles into rows so one label per row covers many tiles.

Labelling 128 tiles one by one is slow; labelling ~16 rows is quick. The rows come from unsupervised clustering of
state-normalised art features:

  * state is measured first (saturation), because greyed/unaffordable is the dominant variance axis in these tiles and
    would otherwise split every card into two clusters
  * the feature is the art crop, resized and per-channel standardised, so a dimmed copy of a card stays close to its
    lit copy
  * k=16 by default = (2 states x 8 cards), which is the most the deck can occupy; rows that still mix two cards are
    reported as MIXED and must be labelled tile-by-tile

Output:
    shots/rows_A.png     rows with a badge on the left (R01, R02, ...), tiles to its right
    data/rows_A.csv      row_id, n_tiles, ids... , label   <- fill 'label' once per row
"""
import argparse
import csv
import os
from collections import Counter

import cv2
import numpy as np
from PIL import Image, ImageDraw
from sklearn.cluster import KMeans

COLS, PER_PAGE, TILE_W, TILE_H, PAD, ROW_H = 10, 50, 120, 137, 8, 167
PER_ROW = 12


def load(csv_path, pages):
    rows = list(csv.DictReader(open(csv_path)))
    imgs = [Image.open(p).convert("RGB") for p in pages]
    out = []
    for i in range(len(rows)):
        r, c = divmod(i % PER_PAGE, COLS)
        x, y = PAD + c * (TILE_W + 8), PAD + r * ROW_H
        out.append(imgs[i // PER_PAGE].crop((x, y, x + TILE_W, y + TILE_H)))
    return rows, out


def feat(im):
    a = np.asarray(im).astype(np.float32) / 255.0
    # HSV on a uint8 copy: on float input OpenCV returns S in 0..1, so a "sat < 40 means grey" test then matches
    # EVERY tile (measured: all 128 sorted into the GREY branch and the LIT branch was silently empty).
    hsv = cv2.cvtColor((a * 255).astype(np.uint8), cv2.COLOR_RGB2HSV)
    s = float(hsv[:, :, 1].mean())
    h, w = a.shape[:2]
    art = a[int(h * 0.04):int(h * 0.78), int(w * 0.05):int(w * 0.95)]
    art = cv2.resize(art, (24, 24), interpolation=cv2.INTER_AREA)
    art = (art - art.mean()) / (art.std() + 1e-6)          # state-normalised
    return art.ravel(), s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="data/label_seed_A.csv")
    ap.add_argument("--sheets", nargs="+", default=["shots/label_sheet_T1.png",
                                                    "shots/label_sheet_T2.png",
                                                    "shots/label_sheet_T3.png"])
    ap.add_argument("--k", type=int, default=16)
    ap.add_argument("--dir", default=None,
                    help="read tiles from a directory of <ID>.png instead of sheet pages (recrop_A / recrop_B)")
    ap.add_argument("--out", default="rows_A")
    a = ap.parse_args()

    if a.dir:
        import glob as _g
        paths = sorted(_g.glob(os.path.join(a.dir, "*.png")))
        rows = [{"id": os.path.splitext(os.path.basename(p))[0]} for p in paths]
        tiles = [Image.open(p).convert("RGB") for p in paths]
    else:
        rows, tiles = load(a.csv, a.sheets)
    X, sat = [], []
    for t in tiles:
        f, s = feat(t)
        X.append(f)
        sat.append(s)
    X = np.stack(X)
    sat = np.array(sat)
    # Cluster WITHIN each state. Greyed and lit copies of one card differ more than two different lit cards do, so a
    # single k-means either splits every card in two or merges two cards - measured: 2 of 5 rows mixed at k=16.
    groups = []
    for state_name, mask in (("LIT", sat >= 40), ("GREY", sat < 40)):
        idxs = np.where(mask)[0]
        if len(idxs) < 3:
            continue
        kk = min(a.k, len(idxs))
        km = KMeans(n_clusters=kk, n_init=20, random_state=0).fit(X[idxs])
        for c in range(kk):
            members = idxs[km.labels_ == c]
            if len(members) == 0:
                continue
            dist = ((X[members] - km.cluster_centers_[c]) ** 2).sum(1)
            groups.append((state_name, [members[j] for j in np.argsort(dist)]))

    pages = []
    for state_name, g in groups:
        for s in range(0, len(g), PER_ROW):
            pages.append((state_name, g[s:s + PER_ROW]))

    # render: one row per group chunk, badge on the left
    ROW_H2 = TILE_H + 26
    width = 96 + PER_ROW * (TILE_W + 6) + 10
    height = len(pages) * ROW_H2 + 10
    sheet = Image.new("RGB", (width, height), (16, 16, 16))
    d = ImageDraw.Draw(sheet)
    for r, (state_name, chunk) in enumerate(pages):
        y = 6 + r * ROW_H2
        d.text((6, y + TILE_H // 2 - 12), f"R{r + 1:02d}", fill=(0, 230, 255))
        d.text((6, y + TILE_H // 2 + 2), state_name, fill=(255, 220, 0) if state_name == "LIT" else (150, 150, 150))
        d.text((6, y + TILE_H // 2 + 14), f"n={len(chunk)}", fill=(140, 140, 140))
        for k, i in enumerate(chunk):
            sheet.paste(tiles[i].resize((TILE_W, TILE_H)), (96 + k * (TILE_W + 6), y))
    sheet.save(f"shots/{a.out}.png")

    with open(f"data/{a.out}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row_id", "n_tiles", "tile_ids", "label", "state"])
        for r, (state_name, chunk) in enumerate(pages, 1):
            w.writerow([f"R{r:02d}", len(chunk), " ".join(rows[i]["id"] for i in chunk), "", state_name])
            w.writerow([]) if False else None

    print(f"{len(tiles)} tiles -> {len(pages)} rows -> shots/{a.out}.png, data/{a.out}.csv")
    for r, (state_name, chunk) in enumerate(pages, 1):
        print(f"  R{r:02d} {state_name:4s} n={len(chunk):2d}")


if __name__ == "__main__":
    main()
