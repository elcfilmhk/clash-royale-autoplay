"""Cluster harvested hand crops into K clusters and render a labelled contact sheet.

The hand reader's blocker is card IDENTITY, and the pipeline that fixes it needs exactly one human/vision pass:
name K clusters once (K=8 for the deck) instead of labelling thousands of crops. This script does the clustering
and renders the sheet; the naming step is separate and must not be guessed inside the clusterer.

    python tools/cluster_hand_sheet.py --k 8 --samples 10

Writes shots/cluster_sheet.png: one row per cluster, `--samples` crops from that cluster, cluster id drawn on the
left. Crop filenames are printed next to each row so a label can be traced back.
"""
import argparse
import glob
import json
import os

import numpy as np
from PIL import Image, ImageDraw
from sklearn.cluster import KMeans

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "hand_crops")
OUT = os.path.join(ROOT, "shots", "cluster_sheet.png")


def feat(path):
    im = Image.open(path).convert("RGB")
    g = np.asarray(im.convert("L").resize((20, 24)), dtype=np.float32) / 255.0
    small = np.asarray(im.resize((12, 14))).astype(np.float32) / 255.0
    return np.concatenate([g.ravel(), small.ravel()])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--samples", type=int, default=10)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()

    files = sorted(glob.glob(os.path.join(SRC, "*.jpg")))
    if not files:
        raise SystemExit("no crops - run tools/harvest_hands.py first")
    X = np.stack([feat(f) for f in files])
    km = KMeans(n_clusters=a.k, n_init=10, random_state=0).fit(X)
    sizes = np.bincount(km.labels_, minlength=a.k).tolist()
    print(f"{len(files)} crops -> {a.k} clusters, sizes {sizes}")

    cw, ch = 120, 156
    W = 70 + a.samples * cw
    H = a.k * (ch + 8)
    sheet = Image.new("RGB", (W, H), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    for c in range(a.k):
        idx = np.where(km.labels_ == c)[0]
        pick = idx[np.linspace(0, len(idx) - 1, min(a.samples, len(idx))).astype(int)]
        y = c * (ch + 8)
        d.text((6, y + ch // 2), f"C{c}", fill=(255, 255, 0))
        for j, i in enumerate(pick):
            im = Image.open(files[i]).convert("RGB").resize((cw - 2, ch))
            sheet.paste(im, (70 + j * cw, y))
        print(f"C{c} n={len(idx)} first={os.path.basename(files[idx[0]])}")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    sheet.save(a.out)
    print("sheet ->", a.out)


if __name__ == "__main__":
    main()
