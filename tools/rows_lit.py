"""Rows from LIT tiles only: cost first, then art, with the cluster count taken from the deck.

Dropping greyed tiles removes the largest source of confusion (desaturation moves a card further from its lit twin
than two different lit cards are apart), so within a cost group the remaining separation is the card itself.

    python tools/rows_lit.py --dir data/lit_tiles --deck spear-giant --out rowsA_lit
"""
import argparse
import csv
import glob
import json
import os
from collections import Counter

import cv2
import numpy as np
from PIL import Image, ImageDraw
from sklearn.cluster import KMeans

from badge_v2 import badge_glyph

COSTS = {"Goblins": 2, "Spear Goblins": 2, "Archers": 3, "Minions": 3, "Cannon": 3, "Arrows": 3,
         "Fireball": 4, "Mini P.E.K.K.A": 4, "Musketeer": 4, "Battle Ram": 4, "Valkyrie": 4,
         "Giant": 5, "Goblin Hut": 5}
TILE_W, TILE_H = 118, 148
PER_ROW = 16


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
    ap.add_argument("--out", default="rows_lit")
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
    deck_cards = json.load(open("data/decks.json"))["decks"][a.deck]["cards"]
    want = Counter(COSTS[c] for c in deck_cards)
    cost_rank = [c for c, _ in want.most_common()]
    cl_rank = [int(c) for c, _ in Counter(km.labels_).most_common()]
    mapping = {cl_rank[k]: cost_rank[k] for k in range(len(cost_rank))}
    cost_of = {keep[j]: mapping.get(int(km.labels_[j])) for j in range(len(keep))}
    print("cost counts:", dict(Counter(cost_of.values())), " expected:", dict(want))

    rows = []
    for cost, n_cards in sorted(want.items()):
        idx = [i for i in cost_of if cost_of[i] == cost]
        if not idx:
            continue
        k = min(n_cards, len(idx))
        F = np.stack([feat(tiles[i]) for i in idx])
        lab = np.zeros(len(idx), int) if k == 1 else KMeans(n_clusters=k, n_init=20, random_state=0).fit_predict(F)
        for c in range(k):
            members = [idx[j] for j in range(len(idx)) if lab[j] == c]
            rows.append((cost, members))

    width = 150 + PER_ROW * (TILE_W + 6) + 20
    sheet = Image.new("RGB", (width, len(rows) * (TILE_H + 30) + 10), (16, 16, 16))
    d = ImageDraw.Draw(sheet)
    for r, (cost, members) in enumerate(rows):
        y = 6 + r * (TILE_H + 30)
        d.text((6, y + TILE_H // 2 - 10), f"R{r + 1:02d}", fill=(0, 230, 255))
        d.text((6, y + TILE_H // 2 + 4), f"cost {cost}", fill=(255, 220, 0))
        d.text((6, y + TILE_H // 2 + 18), f"n={len(members)}", fill=(150, 150, 150))
        for k2, i in enumerate(members[:PER_ROW]):
            sheet.paste(tiles[i].resize((TILE_W, TILE_H)), (150 + k2 * (TILE_W + 6), y))
    sheet.save(f"shots/{a.out}.png")

    with open(f"data/{a.out}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row_id", "cost", "n_tiles", "tile_ids", "label"])
        for r, (cost, members) in enumerate(rows, 1):
            w.writerow([f"R{r:02d}", cost, len(members), " ".join(ids[i] for i in members), ""])
    print(f"{len(rows)} rows -> shots/{a.out}.png")


if __name__ == "__main__":
    main()
