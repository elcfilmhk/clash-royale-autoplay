"""A compact sheet: the most distinct lit tiles per cost group, one per cluster centre.

Labelling 420 tiles is unreasonable and labelling 37 lines is still tedious. But a handful of labels per card is enough:
within a cost group only two or three cards exist, and within-cost nearest-neighbour on lit art was measured at 100%
except Archers/Minions - so a few named exemplars propagate to every tile.

This picks, per cost group, one medoid from each of up to 16 k-means clusters: the most diverse tiles rather than the
first ones, so every appearance of every card gets a chance to appear. Four small sheets, 16 tiles each.

    python tools/sheet_medoids.py --dir data/lit_tiles --deck spear-giant --out med_A
"""
import argparse
import csv
import glob
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw
from sklearn.cluster import KMeans

from badge_v2 import badge_glyph

COSTS = {"Goblins": 2, "Spear Goblins": 2, "Archers": 3, "Minions": 3, "Cannon": 3, "Arrows": 3,
         "Fireball": 4, "Mini P.E.K.K.A": 4, "Musketeer": 4, "Battle Ram": 4, "Valkyrie": 4,
         "Giant": 5, "Goblin Hut": 5}
TILE_W, TILE_H = 118, 148
PER_SHEET = 16
COLS = 8


def feat(tile):
    a = np.asarray(tile.convert("RGB"))
    h, w = a.shape[:2]
    art = a[int(h * 0.03):int(h * 0.62), int(w * 0.05):int(w * 0.95)]
    g = cv2.cvtColor(cv2.resize(art, (40, 40), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    m = cv2.magnitude(gx, gy)
    m = (m - m.mean()) / (m.std() + 1e-6)
    v = m.ravel()
    return v / (np.linalg.norm(v) + 1e-9)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--deck", default="spear-giant")
    ap.add_argument("--out", default="med")
    a = ap.parse_args()

    paths = sorted(glob.glob(os.path.join(a.dir, "*.png")))
    ids = [os.path.splitext(os.path.basename(p))[0] for p in paths]
    tiles = [Image.open(p).convert("RGB") for p in paths]

    glyphs, keep = [], []
    for i, t in enumerate(tiles):
        arr = np.asarray(t)
        h, w = arr.shape[:2]
        g = badge_glyph(Image.fromarray(arr[h - 34:h - 8, w // 2 - 18:w // 2 + 18]))
        if g is not None:
            glyphs.append(g)
            keep.append(i)
    km = KMeans(n_clusters=4, n_init=20, random_state=0).fit(np.stack(glyphs))
    from collections import Counter
    import json
    want = Counter(COSTS[c] for c in json.load(open("data/decks.json"))["decks"][a.deck]["cards"])
    cost_rank = [c for c, _ in want.most_common()]
    cl_rank = [int(c) for c, _ in Counter(km.labels_).most_common()]
    mapping = {cl_rank[k]: cost_rank[k] for k in range(len(cost_rank))}
    cost_of = {keep[j]: mapping.get(int(km.labels_[j])) for j in range(len(keep))}

    rows_csv = []
    sheet_no = 0
    for cost in sorted(want):
        idx = [i for i in cost_of if cost_of[i] == cost]
        if not idx:
            continue
        n = len(idx)
        k = min(PER_SHEET, n)
        F = np.stack([feat(tiles[i]) for i in idx])
        if k == 1:
            picks = idx
        else:
            cl = KMeans(n_clusters=k, n_init=20, random_state=0).fit(F)
            picks = []
            for c in range(k):
                members = [idx[j] for j in range(n) if cl.labels_[j] == c]
                if not members:
                    continue
                centre = cl.cluster_centers_[c]
                best = min(members, key=lambda i: float(np.linalg.norm(F[idx.index(i)] - centre)))
                picks.append(best)

        sheet_no += 1
        rows = (len(picks) + COLS - 1) // COLS
        sheet = Image.new("RGB", (COLS * (TILE_W + 8) + 8, rows * (TILE_H + 24) + 8), (16, 16, 16))
        d = ImageDraw.Draw(sheet)
        for kk, i in enumerate(picks):
            r, c = divmod(kk, COLS)
            x, y = 8 + c * (TILE_W + 8), 8 + r * (TILE_H + 24)
            sheet.paste(tiles[i].resize((TILE_W, TILE_H)), (x, y))
            d.text((x + 2, y + TILE_H + 4), f"{ids[i]}  c{cost}", fill=(255, 220, 0))
        out = f"shots/{a.out}{sheet_no}.png"
        sheet.save(out)
        for i in picks:
            rows_csv.append([f"c{cost}", ids[i]])
        print(f"cost {cost}: {len(idx)} tiles -> sheet {out} with {len(picks)} exemplars")

    with open(f"data/{a.out}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cost", "tile_id", "label"])
        for cost, tid in rows_csv:
            w.writerow([cost, tid, ""])
    print(f"{len(rows_csv)} exemplars listed in data/{a.out}.csv")


if __name__ == "__main__":
    main()
