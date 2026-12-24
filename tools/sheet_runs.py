"""Split the sorted order at real boundaries, so a line is one card instead of an arbitrary wrap.

The previous sheets wrapped every 12 tiles for layout, and a wrap has nothing to do with a card boundary - that is why
lines 3 and 5 held two cards each. Within a cost group the chain order is meaningful, so the boundary can be found:
consecutive distance along the chain is small inside one card and jumps at the transition. This prints that
distribution and then cuts the chain wherever the jump exceeds the threshold.

    python tools/sheet_runs.py --dir data/litrec_A --deck spear-giant --out runsA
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
TILE_W, TILE_H = 112, 140
PER_LINE = 14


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


def chain(F):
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
    ap.add_argument("--out", default="runs")
    ap.add_argument("--cut", type=float, default=0.28, help="cosine jump that counts as a card boundary")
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
    want = Counter(COSTS[c] for c in json.load(open("data/decks.json"))["decks"][a.deck]["cards"])
    cost_rank = [c for c, _ in want.most_common()]
    cl_rank = [int(c) for c, _ in Counter(km.labels_).most_common()]
    mapping = {cl_rank[k]: cost_rank[k] for k in range(len(cost_rank))}
    cost_of = {keep[j]: mapping.get(int(km.labels_[j])) for j in range(len(keep))}

    runs = []
    for cost in sorted(want):
        idx = [i for i in cost_of if cost_of[i] == cost]
        if not idx:
            continue
        F = np.stack([feat(tiles[i]) for i in idx])
        order = chain(F)
        seq = [idx[j] for j in order]
        S = F[order]
        jumps = [1.0 - float(S[k] @ S[k + 1]) for k in range(len(S) - 1)]
        print(f"cost {cost}: {len(seq)} tiles, chain jumps "
              f"median {np.median(jumps):.2f} p90 {np.percentile(jumps, 90):.2f} max {max(jumps):.2f}"
              if jumps else f"cost {cost}: {len(seq)} tile")
        cur = [seq[0]]
        for k, jmp in enumerate(jumps):
            if jmp > a.cut:
                runs.append((cost, cur))
                cur = [seq[k + 1]]
            else:
                cur.append(seq[k + 1])
        if cur:
            runs.append((cost, cur))

    lines = [(c, r[s:s + PER_LINE]) for c, r in runs for s in range(0, len(r), PER_LINE)]
    width = 140 + PER_LINE * (TILE_W + 6) + 20
    sheet = Image.new("RGB", (width, len(lines) * (TILE_H + 26) + 8), (16, 16, 16))
    d = ImageDraw.Draw(sheet)
    for li, (cost, members) in enumerate(lines):
        y = 6 + li * (TILE_H + 26)
        d.text((6, y + TILE_H // 2 - 8), f"R{li + 1:02d}", fill=(0, 230, 255))
        d.text((6, y + TILE_H // 2 + 6), f"c{cost} n={len(members)}", fill=(255, 220, 0))
        for k, i in enumerate(members):
            sheet.paste(tiles[i].resize((TILE_W, TILE_H)), (140 + k * (TILE_W + 6), y))
            d.text((142 + k * (TILE_W + 6), y + TILE_H + 4), ids[i], fill=(190, 190, 190))
    sheet.save(f"shots/{a.out}.png")

    with open(f"data/{a.out}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row_id", "cost", "n_tiles", "tile_ids", "label"])
        for li, (cost, members) in enumerate(lines, 1):
            w.writerow([f"R{li:02d}", cost, len(members), " ".join(ids[i] for i in members), ""])
    print(f"{len(runs)} runs -> {len(lines)} lines -> shots/{a.out}.png")


if __name__ == "__main__":
    main()
