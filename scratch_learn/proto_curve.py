"""Accuracy vs labels-per-cluster, measured on the real 128 tiles (rows_A, 25 rows).

Rows are the tool's (card,state) clusters. Hold out tiles of each row, build a mean prototype from the
rest, and classify the held-out tiles against ALL 25 prototypes. That is the honest question "how many
labelled tiles per cluster before the prototype stops moving".
"""
import csv, sys
import numpy as np
from PIL import Image
sys.path.insert(0, ".")
sys.path.insert(0, "tools")
from group_tiles_rows import feat

TILE_W, TILE_H, ROW_H2 = 120, 137, 163

def load_deck(name):
    rows = list(csv.DictReader(open(f"data/rows_{name}.csv")))
    img = Image.open(f"shots/rows_{name}.png").convert("RGB")
    X, y = [], []
    for r, row in enumerate(rows):
        yy = 6 + r * ROW_H2
        for k in range(int(row["n_tiles"])):
            x = 96 + k * (TILE_W + 6)
            f, s = feat(img.crop((x, yy, x + TILE_W, yy + TILE_H)))
            X.append(f); y.append(row["row_id"])
    return np.stack(X), np.array(y)

X, y = load_deck("A")
print(f"{X.shape[0]} tiles, {len(set(y))} rows")
rng = np.random.RandomState(0)
print(" k_per_row  trials   held-out acc (mean +- sd)")
for k in (1, 2, 3, 4):
    accs = []
    for t in range(200):
        proto, held = {}, []
        ok = True
        for rid in set(y):
            idx = np.where(y == rid)[0]
            if len(idx) < 2: continue                      # singleton row: prototype only
            kk = min(k, len(idx) - 1)
            pick = rng.choice(idx, kk, replace=False)
            m = X[pick].mean(0); proto[rid] = m / (np.linalg.norm(m) + 1e-6)
            for j in np.setdiff1d(idx, pick): held.append((rid, j))
        if not ok: continue
        keys = sorted(proto); M = np.stack([proto[r] for r in keys])
        hit = 0
        for rid, j in held:
            d = X[j] @ M.T
            hit += int(keys[int(d.argmax())] == rid)
        accs.append(hit / len(held))
    print(f"   {k:2d}      {len(accs):3d}      {100*np.mean(accs):.1f} +- {100*np.std(accs):.1f}")
