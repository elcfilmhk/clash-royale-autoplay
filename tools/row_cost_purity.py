"""Check row purity with the badge, which the corrected crop finally exposes.

Rows are grouped from pixels, so a grouping can look tidy and still mix two cards. The elixir badge is an independent
witness: every card in a row must carry the same cost. Deck costs are 2:2:3:3:4:4:4:5, so a row whose tiles fall into
two cost groups is provably mixing cards.

Badge glyph -> 4-way k-means over the whole tile set (cost identity is not needed, only agreement), then per-row purity.

    python tools/row_cost_purity.py --rows data/rows_A.csv --dir data/recrop_A2
"""
import argparse
import csv
import os
from collections import Counter

import numpy as np
from PIL import Image
from sklearn.cluster import KMeans

from badge_v2 import badge_glyph

# badge sits at the bottom-centre of a correctly cropped card: x +-18, y -34..-8 from the card's bottom edge
def cost_glyph(tile):
    a = np.asarray(tile.convert("RGB"))
    h, w = a.shape[:2]
    box = a[h - 34:h - 8, w // 2 - 18:w // 2 + 18]
    return badge_glyph(Image.fromarray(box))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", required=True)
    ap.add_argument("--dir", required=True)
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.rows)))
    ids, glyphs = [], []
    for r in rows:
        for tid in r["tile_ids"].split():
            p = os.path.join(a.dir, tid + ".png")
            if not os.path.exists(p):
                continue
            g = cost_glyph(Image.open(p))
            if g is not None:
                ids.append(tid)
                glyphs.append(g)
    if len(glyphs) < 20:
        raise SystemExit(f"only {len(glyphs)} readable badges - cannot judge purity")
    X = np.stack(glyphs)
    km = KMeans(n_clusters=4, n_init=20, random_state=0).fit(X)
    cost_of = dict(zip(ids, km.labels_))

    print(f"{len(ids)} tiles with a readable badge")
    print("cost-group distribution:", sorted(Counter(cost_of.values()).items()))
    pure = mixed = 0
    for r in rows:
        lab = [cost_of[t] for t in r["tile_ids"].split() if t in cost_of]
        if len(lab) < 3:
            continue
        top, n = Counter(lab).most_common(1)[0]
        frac = n / len(lab)
        flag = "OK " if frac >= 0.85 else "MIX"
        if frac >= 0.85:
            pure += 1
        else:
            mixed += 1
        print(f"  {r['row_id']}: {flag} {frac * 100:3.0f}% one cost  groups={sorted(set(lab))}")
    print(f"rows judged pure (>=85% one cost): {pure}, mixed: {mixed}")


if __name__ == "__main__":
    main()
