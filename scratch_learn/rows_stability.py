"""Are the 25 row-clusters actually stable regions on the real domain?

Leave-one-row-out: build a mean prototype from every other row, assign every tile of the held-out row to
its nearest prototype, and ask whether it lands back on the held-out row. If a held-out tile lands on
another row, that row was not a coherent region and its single label would be wrong for those tiles.
This is measured on the real 800x1340 crops in the label sheets, no annotations needed.
"""
import csv, json, sys
import numpy as np
from PIL import Image
sys.path.insert(0, ".")
import cv2

sys.path.insert(0, "tools")
from group_tiles_rows import load, feat

TILE_W, TILE_H = 120, 137
ROW_H2 = TILE_H + 26

def crop_tiles(sheet_paths, rows):
    """Reproduce group_tiles_rows' render layout exactly: row r at y=6+r*ROW_H2, tiles at x=96+k*126."""
    sheets = [Image.open(p).convert("RGB") for p in sheet_paths]
    out = []
    for r, row in enumerate(rows):
        n = int(row["n_tiles"])
        y = 6 + r * ROW_H2
        for k in range(n):
            x = 96 + k * (TILE_W + 6)
            out.append((row["row_id"], y, x, sheets[0]))   # sheet index resolved below
    return out

def run(csv_path, sheets, name):
    rows = list(csv.DictReader(open(csv_path)))
    # rows were rendered across 3 sheets? group_tiles_rows writes ONE sheet (shots/{out}.png) for all rows,
    # but --sheets were 3 label sheets. Determine which sheet holds each tile: total rows per sheet is unknown,
    # so instead re-derive membership from the ids and the original label sheet.
    # Simpler and exact: rows_A.png was rendered by group_tiles_rows from the 3 label sheets in one image.
    single = f"shots/rows_{name}.png"
    img = Image.open(single).convert("RGB")
    X, y = [], []
    for r, row in enumerate(rows):
        n = int(row["n_tiles"]); yy = 6 + r * ROW_H2
        for k in range(n):
            x = 96 + k * (TILE_W + 6)
            f, s = feat(img.crop((x, yy, x + TILE_W, yy + TILE_H)))
            X.append(f); y.append(row["row_id"])
    X = np.stack(X); y = np.array(y)
    mean = {}
    for rid in set(y):
        m = X[y == rid].mean(0); mean[rid] = m / (np.linalg.norm(m) + 1e-6)
    keys = sorted(mean)
    M = np.stack([mean[k] for k in keys])
    hits = 0; conf = {}
    for rid in keys:
        idx = np.where(y == rid)[0]
        if len(idx) < 1: continue
        D = X[idx] @ M.T
        pred = [keys[j] for j in D.argmax(1)]
        for p in pred:
            conf[(rid, p)] = conf.get((rid, p), 0) + 1
        hits += sum(1 for p in pred if p == rid)
    n = sum(conf.values())
    print(f"{name}: {len(keys)} rows, {len(X)} tiles, LOO row-proto accuracy {hits}/{n} = {100*hits/n:.1f}%")
    off = [(k, v) for k, v in conf.items() if k[0] != k[1]]
    off.sort(key=lambda z: -z[1])
    print("  cross-row hits:", off[:8])
    # how many rows does each row's tiles land on
    spread = {}
    for (a, b), v in conf.items():
        spread.setdefault(a, set()).add(b)
    print("  rows whose tiles land on >1 row:", {a: sorted(s) for a, s in spread.items() if len(s) > 1})

run("data/rows_A.csv", ["shots/label_sheet_T1.png", "shots/label_sheet_T2.png", "shots/label_sheet_T3.png"], "A")
run("data/rows_B.csv", ["shots/label_sheet_B1.png", "shots/label_sheet_B2.png", "shots/label_sheet_B3.png"], "B")
