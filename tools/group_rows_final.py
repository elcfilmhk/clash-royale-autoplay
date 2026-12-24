"""Final row grouping: EMPTY gets its own row, and rows are only formed when the tiles actually cohere.

Two defects in the previous sheets, both reported by the owner and both real:
  * the flat blue crown backplate was grouped with real cards - the reader has no EMPTY class and neither did the
    grouping, even though the backplate is trivially detectable (no edges, no colour)
  * rows were forced to the deck's card count (k per cost), so when two same-cost cards were close the k-means split
    them and when they were not it merged them - a forced k always produces k clusters, right or wrong

So: detect EMPTY first and give it its own row; then cluster the rest by cohesion rather than by a fixed count.
Agglomerative clustering with a distance threshold only merges tiles that are actually similar, so a bad merge shows up
as a row of strangers instead of being hidden inside a tidy k.

    python tools/group_rows_final.py --dir data/recrop_A2 --deck spear-giant --out rows_A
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
TILE_W, TILE_H = 118, 148
PER_ROW = 14


def stats(tile):
    a = np.asarray(tile.convert("RGB"))
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    edge = float(np.mean(np.hypot(gx, gy)))
    sat = float(cv2.cvtColor(a, cv2.COLOR_RGB2HSV)[:, :, 1].mean())
    return edge, sat, float(g.std())


def is_empty(edge, sat, std):
    """A backplate: almost no edges, almost no colour, almost no variation."""
    return edge < 18.0 or (sat < 20.0 and std < 18.0)


def cost_glyph(tile):
    a = np.asarray(tile.convert("RGB"))
    h, w = a.shape[:2]
    g = badge_glyph(Image.fromarray(a[h - 34:h - 8, w // 2 - 18:w // 2 + 18]))
    return None if g is None else g


def art_feat(tile):
    """State-invariant: normalised gradient magnitude of the art region, so lit and grey copies coincide."""
    a = np.asarray(tile.convert("RGB"))
    h, w = a.shape[:2]
    art = a[int(h * 0.03):int(h * 0.62), int(w * 0.05):int(w * 0.95)]
    g = cv2.cvtColor(cv2.resize(art, (40, 40), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    m = cv2.magnitude(gx, gy)
    m = (m - m.mean()) / (m.std() + 1e-6)
    return m.ravel() / (np.linalg.norm(m.ravel()) + 1e-9)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--deck", default="spear-giant")
    ap.add_argument("--out", default="rows")
    ap.add_argument("--dist", type=float, default=0.16, help="cosine distance at which two tiles are still 'same card'")
    a = ap.parse_args()

    paths = sorted(glob.glob(os.path.join(a.dir, "*.png")))
    ids = [os.path.splitext(os.path.basename(p))[0] for p in paths]
    tiles = [Image.open(p).convert("RGB") for p in paths]

    empty_idx, card_idx = [], []
    for i, t in enumerate(tiles):
        e, s, sd = stats(t)
        (empty_idx if is_empty(e, s, sd) else card_idx).append(i)
    print(f"{len(tiles)} tiles: {len(card_idx)} cards, {len(empty_idx)} EMPTY")

    # cost per card tile
    glyphs, keep = [], []
    for i in card_idx:
        g = cost_glyph(tiles[i])
        if g is not None:
            glyphs.append(g)
            keep.append(i)
    cost_of = {}
    if glyphs:
        km = KMeans(n_clusters=4, n_init=20, random_state=0).fit(np.stack(glyphs))
        sizes = Counter(km.labels_)
        deck_cards = json.load(open("data/decks.json"))["decks"][a.deck]["cards"]
        want = Counter(COSTS[c] for c in deck_cards)
        # pair clusters to costs by RANK of size, largest cluster = the most common cost in this deck
        cost_rank = [c for c, _ in want.most_common()]
        cluster_rank = [int(c) for c, _ in sizes.most_common()]
        mapping = {cluster_rank[k]: cost_rank[k] for k in range(min(len(cost_rank), len(cluster_rank)))}
        for j, i in enumerate(keep):
            cost_of[i] = mapping.get(int(km.labels_[j]))

    rows = []
    if empty_idx:
        rows.append(("EMPTY", None, empty_idx))
    for cost in sorted({v for v in cost_of.values() if v}):
        idx = [i for i in cost_of if cost_of[i] == cost]
        if not idx:
            continue
        F = np.stack([art_feat(tiles[i]) for i in idx])
        if len(idx) == 1:
            rows.append(("card", cost, idx))
            continue
        try:
            lab = AgglomerativeClustering(n_clusters=None, distance_threshold=a.dist,
                                          metric="cosine", linkage="average").fit_predict(F)
        except TypeError:                                   # older sklearn: affinity -> metric
            lab = AgglomerativeClustering(n_clusters=None, distance_threshold=a.dist,
                                          affinity="cosine", linkage="average").fit_predict(F)
        for c in sorted(set(lab.tolist())):
            members = [idx[j] for j in range(len(idx)) if lab[j] == c]
            rows.append(("card", cost, members))

    rows.sort(key=lambda r: (-len(r[2])))
    width = 150 + PER_ROW * (TILE_W + 6) + 20
    sheet = Image.new("RGB", (width, len(rows) * (TILE_H + 30) + 10), (16, 16, 16))
    d = ImageDraw.Draw(sheet)
    for r, (kind, cost, members) in enumerate(rows):
        y = 6 + r * (TILE_H + 30)
        d.text((6, y + TILE_H // 2 - 12), f"R{r + 1:02d}", fill=(0, 230, 255))
        d.text((6, y + TILE_H // 2 + 4), "EMPTY" if kind == "EMPTY" else f"cost {cost}",
               fill=(255, 120, 120) if kind == "EMPTY" else (255, 220, 0))
        d.text((6, y + TILE_H // 2 + 18), f"n={len(members)}", fill=(150, 150, 150))
        for k, i in enumerate(members[:PER_ROW]):
            sheet.paste(tiles[i].resize((TILE_W, TILE_H)), (150 + k * (TILE_W + 6), y))
    sheet.save(f"shots/{a.out}.png")

    with open(f"data/{a.out}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row_id", "kind", "cost", "n_tiles", "tile_ids", "label"])
        for r, (kind, cost, members) in enumerate(rows, 1):
            w.writerow([f"R{r:02d}", kind, cost or "", len(members), " ".join(ids[i] for i in members), ""])

    print(f"{len(rows)} rows:")
    for r, (kind, cost, m) in enumerate(rows, 1):
        print(f"  R{r:02d} {kind:5s} cost={cost} n={len(m)}")


if __name__ == "__main__":
    main()
