"""Present tiles SORTED BY SIMILARITY instead of asserting groups.

Three attempts at automatic grouping all produced rows that the badge proved were mixed, so the tool stops pretending it
knows the answer. What it can do reliably is put similar tiles next to each other: a greedy nearest-neighbour chain
starts from the most typical tile of a cost group and repeatedly takes the most similar unvisited one, so copies of the
same card land in contiguous runs.

The owner then marks boundaries - "T014-T028 Goblins, T029-T033 Spear Goblins" - which is far quicker than naming each
tile, and does not inherit a clustering error.

EMPTY tiles are detected on the INTERIOR of the tile only: the card frame and border add edges that mask a flat
backplate, which is why the first detector found 1 EMPTY where there are clearly several.

    python tools/sheet_sorted.py --dir data/recrop_A2 --deck spear-giant --out sorted_A
"""
import argparse
import csv
import glob
import json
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
PER_ROW = 12


def interior(tile):
    a = np.asarray(tile.convert("RGB"))
    h, w = a.shape[:2]
    return a[int(h * 0.10):int(h * 0.80), int(w * 0.12):int(w * 0.88)]


def flatness(tile):
    a = interior(tile)
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    return float(np.mean(np.hypot(gx, gy))), float(cv2.cvtColor(a, cv2.COLOR_RGB2HSV)[:, :, 1].mean())


def feat(tile):
    g = cv2.cvtColor(cv2.resize(interior(tile), (40, 40), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    m = cv2.magnitude(gx, gy)
    m = (m - m.mean()) / (m.std() + 1e-6)
    v = m.ravel()
    return v / (np.linalg.norm(v) + 1e-9)


def chain(F):
    """Greedy nearest-neighbour ordering: start at the medoid, then repeatedly take the closest unvisited tile."""
    n = len(F)
    if n <= 2:
        return list(range(n))
    d = 1.0 - F @ F.T
    start = int(np.argmin(d.sum(1)))
    order, unused = [start], set(range(n)) - {start}
    while unused:
        last = order[-1]
        nxt = min(unused, key=lambda j: d[last, j])
        order.append(nxt)
        unused.remove(nxt)
    return order


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--deck", default="spear-giant")
    ap.add_argument("--out", default="sorted")
    a = ap.parse_args()

    paths = sorted(glob.glob(os.path.join(a.dir, "*.png")))
    ids = [os.path.splitext(os.path.basename(p))[0] for p in paths]
    tiles = [Image.open(p).convert("RGB") for p in paths]

    empty, cards = [], []
    for i, t in enumerate(tiles):
        e, s = flatness(t)
        # Measured on 128 real tiles: the blue crown backplate sits at edge energy 10-13 with saturation ~245 and grey
        # std 6-7; the next quietest real card starts at 43.7. So a hard edge-energy cut at 20 separates them with a
        # wide gap either side - and it must not test low saturation, because the backplate is a vivid blue.
        (empty if e < 20.0 else cards).append(i)
    print(f"{len(tiles)} tiles: {len(cards)} cards, {len(empty)} EMPTY")

    glyphs, keep = [], []
    for i in cards:
        a_img = np.asarray(tiles[i])
        h, w = a_img.shape[:2]
        g = badge_glyph(Image.fromarray(a_img[h - 34:h - 8, w // 2 - 18:w // 2 + 18]))
        if g is not None:
            glyphs.append(g)
            keep.append(i)
    km = KMeans(n_clusters=4, n_init=20, random_state=0).fit(np.stack(glyphs))
    deck_cards = json.load(open("data/decks.json"))["decks"][a.deck]["cards"]
    from collections import Counter
    want = Counter(COSTS[c] for c in deck_cards)
    cost_rank = [c for c, _ in want.most_common()]
    cl_rank = [int(c) for c, _ in Counter(km.labels_).most_common()]
    mapping = {cl_rank[k]: cost_rank[k] for k in range(len(cost_rank))}
    cost_of = {keep[j]: mapping.get(int(km.labels_[j])) for j in range(len(keep))}

    groups = [("EMPTY", empty)] if empty else []
    for cost in sorted({v for v in cost_of.values() if v}):
        idx = [i for i in cost_of if cost_of[i] == cost]
        if len(idx) < 2:
            groups.append((f"cost {cost}", idx))
            continue
        F = np.stack([feat(tiles[i]) for i in idx])
        order = chain(F)
        groups.append((f"cost {cost}", [idx[j] for j in order]))

    rows = [(name, members[s:s + PER_ROW]) for name, members in groups for s in range(0, len(members), PER_ROW)]
    width = 150 + PER_ROW * (TILE_W + 6) + 20
    sheet = Image.new("RGB", (width, len(rows) * (TILE_H + 34) + 10), (16, 16, 16))
    d = ImageDraw.Draw(sheet)
    for r, (name, members) in enumerate(rows):
        y = 6 + r * (TILE_H + 34)
        d.text((6, y + TILE_H // 2 - 8), f"L{r + 1:02d}", fill=(0, 230, 255))
        d.text((6, y + TILE_H // 2 + 6), name, fill=(255, 220, 0) if "cost" in name else (255, 120, 120))
        for k, i in enumerate(members):
            sheet.paste(tiles[i].resize((TILE_W, TILE_H)), (150 + k * (TILE_W + 6), y))
            d.text((152 + k * (TILE_W + 6), y + TILE_H + 4), ids[i], fill=(200, 200, 200))
    sheet.save(f"shots/{a.out}.png")

    with open(f"data/{a.out}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["line_id", "group", "tile_ids"])
        for r, (name, members) in enumerate(rows, 1):
            w.writerow([f"L{r:02d}", name, " ".join(ids[i] for i in members)])
    print(f"{len(rows)} lines written to shots/{a.out}.png; boundaries in data/{a.out}.csv")


if __name__ == "__main__":
    main()
