"""One row per card, with its greyed (unaffordable) copies attached - not a separate row.

Clustering inside each state was the right call for pixel distance: a greyed card differs from its lit twin more than
two different lit cards differ, so a single k-means either splits every card in two or merges two cards. But that made
labelling awkward - the same card appeared as two rows, and the reason was invisible in the output.

This pairs the states instead: cluster within state as before, then match grey clusters to lit clusters on a
state-invariant feature (normalised gradient magnitude of the art, which survives desaturation). Each merged group is
one row - lit tiles first, then grey - so one answer covers both appearances of the same card.

    python tools/group_rows_paired.py --dir data/recrop_A2 --out rows_A --k 8
"""
import argparse
import csv
import glob
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy.optimize import linear_sum_assignment
from sklearn.cluster import KMeans

PER_ROW = 14
TILE_W, TILE_H = 120, 150
GAP = 10


def state_and_feat(im):
    a = np.asarray(im.convert("RGB"))
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    sat = float(hsv[:, :, 1].mean())
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    g = cv2.resize(g, (48, 48), interpolation=cv2.INTER_AREA)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    m = cv2.magnitude(gx, gy)
    m = (m - m.mean()) / (m.std() + 1e-6)
    return sat, m.ravel()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--out", default="rows")
    ap.add_argument("--k", type=int, default=8, help="clusters per state (8 cards in the deck)")
    a = ap.parse_args()

    paths = sorted(glob.glob(os.path.join(a.dir, "*.png")))
    ids = [os.path.splitext(os.path.basename(p))[0] for p in paths]
    tiles = [Image.open(p).convert("RGB") for p in paths]
    sat, X = [], []
    for t in tiles:
        s, f = state_and_feat(t)
        sat.append(s)
        X.append(f)
    X = np.stack(X)
    sat = np.array(sat)
    lit_mask = sat >= 40

    def cluster(mask):
        idx = np.where(mask)[0]
        if len(idx) < 3:
            return None, None
        k = min(a.k, len(idx))
        km = KMeans(n_clusters=k, n_init=20, random_state=0).fit(X[idx])
        cent = km.cluster_centers_
        cent = cent / (np.linalg.norm(cent, axis=1, keepdims=True) + 1e-9)
        groups = [[idx[j] for j in range(len(idx)) if km.labels_[j] == c] for c in range(k)]
        return cent, groups

    lit_c, lit_g = cluster(lit_mask)
    grey_c, grey_g = cluster(~lit_mask)

    merged = []
    if lit_g is not None:
        for g in lit_g:
            merged.append({"lit": list(g), "grey": []})
    if grey_g is not None:
        if lit_c is not None:
            cost = 1.0 - grey_c @ lit_c.T                 # cosine distance between state-invariant centroids
            rows, cols = linear_sum_assignment(cost)
            assign = {r: c for r, c in zip(rows, cols)}
        else:
            assign = {}
        for gr, g in enumerate(grey_g):
            if gr in assign:
                merged[assign[gr]]["grey"] = list(g)
            else:
                merged.append({"lit": [], "grey": list(g)})

    merged = [m for m in merged if m["lit"] or m["grey"]]
    merged.sort(key=lambda m: -len(m["lit"]) - len(m["grey"]))

    rows_out = []
    for i, m in enumerate(merged, 1):
        members = m["lit"] + m["grey"]
        rows_out.append((f"R{i:02d}", m, members))

    # render: one row per card, lit block then grey block
    width = 130 + PER_ROW * (TILE_W + 6) + 20
    height = len(rows_out) * (TILE_H + 30) + 10
    sheet = Image.new("RGB", (width, height), (16, 16, 16))
    d = ImageDraw.Draw(sheet)
    for r, (rid, m, members) in enumerate(rows_out):
        y = 6 + r * (TILE_H + 30)
        d.text((6, y + TILE_H // 2 - 14), rid, fill=(0, 230, 255))
        d.text((6, y + TILE_H // 2), f"{len(m['lit'])} lit", fill=(255, 220, 0))
        d.text((6, y + TILE_H // 2 + 12), f"{len(m['grey'])} grey", fill=(150, 150, 150))
        x = 130
        for k, idx in enumerate(m["lit"] + m["grey"]):
            if k == len(m["lit"]) and m["grey"]:
                x += GAP
            sheet.paste(tiles[idx].resize((TILE_W, TILE_H)), (x, y))
            x += TILE_W + 6
    sheet.save(f"shots/{a.out}.png")

    with open(f"data/{a.out}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row_id", "n_lit", "n_grey", "tile_ids", "label"])
        for rid, m, members in rows_out:
            w.writerow([rid, len(m["lit"]), len(m["grey"]), " ".join(ids[i] for i in members), ""])

    print(f"{len(tiles)} tiles -> {len(rows_out)} rows (one per card, states paired)")
    for rid, m, _ in rows_out:
        print(f"  {rid}: {len(m['lit'])} lit + {len(m['grey'])} grey")


if __name__ == "__main__":
    main()
