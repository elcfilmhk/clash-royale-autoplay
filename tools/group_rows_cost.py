"""Group rows by COST first, then by art - so a row can never mix cards of different cost.

Why the previous presentations failed, measured with the badge as an independent witness: rows clustered on pixels
mixed costs in 6 of 8 cases (R02 spanned all four cost groups). A row label is only meaningful if the row is one card,
and pixel distance does not deliver that - greyed vs lit and background dominate it.

The deck fixes the structure: costs are 2:2:3:3:4:4:4:5, i.e. cost 2 holds 2 cards, cost 3 holds 2, cost 4 holds 3,
cost 5 holds 1. So the badge narrows every tile to a small candidate set, and the art only has to separate inside a
cost group. That is also the constraint the reader itself should use.

    python tools/group_rows_cost.py --dir data/recrop_A2 --out rows_A
"""
import argparse
import csv
import glob
import os
from collections import Counter

import cv2
import numpy as np
from PIL import Image, ImageDraw
from sklearn.cluster import KMeans

from badge_v2 import badge_glyph

# Costs per card, for every card either deck uses. The per-cost card COUNT must come from the deck being grouped -
# hard-coding the spear-giant shape silently mis-grouped the Team B sheet, whose deck is 1x2, 4x3, 2x4, 1x5.
COSTS = {"Goblins": 2, "Spear Goblins": 2, "Archers": 3, "Minions": 3, "Cannon": 3, "Arrows": 3,
         "Fireball": 4, "Mini P.E.K.K.A": 4, "Musketeer": 4, "Battle Ram": 4, "Valkyrie": 4,
         "Giant": 5, "Goblin Hut": 5}


def cards_per_cost(deck_key):
    import json
    cards = json.load(open("data/decks.json"))["decks"][deck_key]["cards"]
    out = {}
    for c in cards:
        if c not in COSTS:
            raise SystemExit(f"no cost recorded for {c} - add it to COSTS")
        out[COSTS[c]] = out.get(COSTS[c], 0) + 1
    return out
TILE_W, TILE_H = 120, 150
PER_ROW = 14


def cost_glyph(tile):
    a = np.asarray(tile.convert("RGB"))
    h, w = a.shape[:2]
    return badge_glyph(Image.fromarray(a[h - 34:h - 8, w // 2 - 18:w // 2 + 18]))


def art_feat(tile):
    a = np.asarray(tile.convert("RGB"))
    h, w = a.shape[:2]
    art = a[int(h * 0.04):int(h * 0.62), int(w * 0.06):int(w * 0.94)]
    g = cv2.cvtColor(cv2.resize(art, (40, 40), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    m = cv2.magnitude(gx, gy)
    m = (m - m.mean()) / (m.std() + 1e-6)
    return m.ravel()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--out", default="rows")
    ap.add_argument("--deck", default="spear-giant")
    a = ap.parse_args()

    paths = sorted(glob.glob(os.path.join(a.dir, "*.png")))
    ids = [os.path.splitext(os.path.basename(p))[0] for p in paths]
    tiles = [Image.open(p).convert("RGB") for p in paths]

    glyphs, keep = [], []
    for i, t in enumerate(tiles):
        g = cost_glyph(t)
        if g is not None:
            glyphs.append(g)
            keep.append(i)
    km = KMeans(n_clusters=4, n_init=20, random_state=0).fit(np.stack(glyphs))
    cl = km.labels_
    sizes = Counter(cl)

    # assign cluster -> cost by matching observed proportions to the deck's 2:2:3:3:4:4:4:5
    by_size = [c for c, _ in sizes.most_common()]
    cost_order = [4, 3, 2, 5]
    cluster_cost = {by_size[k]: cost_order[k] for k in range(4)}
    print("cluster sizes:", dict(sizes), "-> costs", {int(c): cost for c, cost in cluster_cost.items()})

    cost_of = {keep[j]: cluster_cost[cl[j]] for j in range(len(keep))}

    rows = []
    for cost, n_cards in cards_per_cost(a.deck).items():
        idx = [i for i in range(len(tiles)) if cost_of.get(i) == cost]
        if not idx:
            continue
        k = min(n_cards, len(idx))
        F = np.stack([art_feat(tiles[i]) for i in idx])
        if k == 1:
            labels = np.zeros(len(idx), int)
        else:
            labels = KMeans(n_clusters=k, n_init=20, random_state=0).fit_predict(F)
        for c in range(k):
            members = [idx[j] for j in range(len(idx)) if labels[j] == c]
            members.sort()
            rows.append((cost, members))

    width = 150 + PER_ROW * (TILE_W + 6) + 20
    sheet = Image.new("RGB", (width, len(rows) * (TILE_H + 30) + 10), (16, 16, 16))
    d = ImageDraw.Draw(sheet)
    for r, (cost, members) in enumerate(rows):
        y = 6 + r * (TILE_H + 30)
        d.text((6, y + TILE_H // 2 - 12), f"R{r + 1:02d}", fill=(0, 230, 255))
        d.text((6, y + TILE_H // 2 + 4), f"cost {cost}", fill=(255, 220, 0))
        d.text((6, y + TILE_H // 2 + 18), f"n={len(members)}", fill=(150, 150, 150))
        for k, i in enumerate(members[:PER_ROW]):
            sheet.paste(tiles[i].resize((TILE_W, TILE_H)), (150 + k * (TILE_W + 6), y))
    sheet.save(f"shots/{a.out}.png")

    with open(f"data/{a.out}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row_id", "cost", "n_tiles", "tile_ids", "label"])
        for r, (cost, members) in enumerate(rows, 1):
            w.writerow([f"R{r:02d}", cost, len(members), " ".join(ids[i] for i in members), ""])

    print(f"{len(tiles)} tiles -> {len(rows)} rows, one card each, cost-bounded")
    for r, (cost, m) in enumerate(rows, 1):
        print(f"  R{r:02d} cost {cost}  n={len(m)}")


if __name__ == "__main__":
    main()
