"""Rows that pass their own coherence test, picked automatically instead of guessed.

Forced k-means produced rows that fail objectively: measured on the last sheet, 4 of 8 rows had internal similarity
BELOW their best match to a different row (R02: intra 0.23 vs 0.99 outside) - i.e. the tiles in a row were less alike
than tiles in other rows.

So the grouping now searches for the coarsest partition that passes: for each cost group, agglomerative clustering at a
range of cosine-distance thresholds, and a partition is accepted only if EVERY cluster is more like itself than like any
other cluster (intra > best-outside + margin). The largest threshold that passes wins, because it yields the fewest
rows. If nothing passes, the group is emitted as singletons - honest, and still labelable.

    python tools/rows_lit_auto.py --dir data/lit_tiles --deck spear-giant --out rowsA_lit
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
from sklearn.cluster import AgglomerativeClustering, KMeans

from badge_v2 import badge_glyph

COSTS = {"Goblins": 2, "Spear Goblins": 2, "Archers": 3, "Minions": 3, "Cannon": 3, "Arrows": 3,
         "Fireball": 4, "Mini P.E.K.K.A": 4, "Musketeer": 4, "Battle Ram": 4, "Valkyrie": 4,
         "Giant": 5, "Goblin Hut": 5}
TILE_W, TILE_H = 112, 140
PER_ROW = 16
MARGIN = 0.08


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


def coherent(F, labels):
    """Every cluster must be more like itself than like any other cluster."""
    out = []
    for c in set(labels.tolist()):
        idx = np.where(labels == c)[0]
        if len(idx) == 1:
            continue
        V = F[idx]
        intra = float((V @ V.T)[np.triu_indices(len(idx), 1)].mean())
        rest = np.delete(F, idx, axis=0)
        if len(rest) == 0:
            continue
        best = float((V @ rest.T).max())
        out.append((intra, best))
    return all(i > b + MARGIN for i, b in out), out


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

    F_all = np.stack([feat(t) for t in tiles])
    rows = []
    for cost in sorted(want):
        idx = [i for i in cost_of if cost_of[i] == cost]
        if not idx:
            continue
        F = F_all[idx]
        chosen = None
        for thr in (0.70, 0.60, 0.50, 0.42, 0.34, 0.28, 0.22, 0.16):
            try:
                lab = AgglomerativeClustering(n_clusters=None, distance_threshold=thr,
                                              metric="cosine", linkage="average").fit_predict(F)
            except TypeError:
                lab = AgglomerativeClustering(n_clusters=None, distance_threshold=thr,
                                              affinity="cosine", linkage="average").fit_predict(F)
            if len(set(lab.tolist())) == 1:
                continue
            ok, detail = coherent(F, lab)
            if ok:
                chosen = (thr, lab)
                break
        if chosen is None:
            print(f"  cost {cost}: no coherent partition - emitting singletons")
            for i in idx:
                rows.append((cost, [i]))
        else:
            thr, lab = chosen
            print(f"  cost {cost}: threshold {thr} -> {len(set(lab.tolist()))} rows "
                  f"(target {want[cost]} cards)")
            for c in sorted(set(lab.tolist())):
                rows.append((cost, [idx[j] for j in range(len(idx)) if lab[j] == c]))

    width = 140 + PER_ROW * (TILE_W + 6) + 20
    sheet = Image.new("RGB", (width, len(rows) * (TILE_H + 26) + 8), (16, 16, 16))
    d = ImageDraw.Draw(sheet)
    for r, (cost, members) in enumerate(rows):
        y = 6 + r * (TILE_H + 26)
        d.text((6, y + TILE_H // 2 - 8), f"R{r + 1:02d}", fill=(0, 230, 255))
        d.text((6, y + TILE_H // 2 + 4), f"c{cost} n={len(members)}", fill=(255, 220, 0))
        for k, i in enumerate(members[:PER_ROW]):
            sheet.paste(tiles[i].resize((TILE_W, TILE_H)), (140 + k * (TILE_W + 6), y))
    sheet.save(f"shots/{a.out}.png")

    with open(f"data/{a.out}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row_id", "cost", "n_tiles", "tile_ids", "label"])
        for r, (cost, members) in enumerate(rows, 1):
            w.writerow([f"R{r:02d}", cost, len(members), " ".join(ids[i] for i in members), ""])
    print(f"{len(rows)} rows -> shots/{a.out}.png")


if __name__ == "__main__":
    main()
