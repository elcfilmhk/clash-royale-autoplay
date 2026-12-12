"""Are the hand's eight cards separable at all? Cluster the tiles, then check each cluster against the cost badge.

No ground-truth names exist for battle tiles, so identity cannot be scored directly. But two properties must hold for
ANY sane hand model, and both are checkable without labels:

  1. COST PURITY - a cluster that mixes costs (say 3 and 5) is provably wrong, because the badge reads those apart
     with 92/92 agreement on the unique cost-5 Giant.
  2. FRAME DISTINCTNESS - the four slots of one frame must land in four different clusters (a deck holds one copy).

If clustering fails those, no downstream matcher can work and the answer is a learned model, not tuning.

    python tools/hand_clusters_cost.py --max 500
"""
import argparse
import glob

import numpy as np
from PIL import Image
from sklearn.cluster import KMeans

from autoplay.senses import SLOTS, Senses

BADGE = (-20, 46, 20, 78)


def tile_feat(img):
    """Art region only, contrast-normalised: exposure and the greyed overlay are divided out."""
    a = np.asarray(img.convert("RGB").resize((32, 32), Image.LANCZOS), dtype=np.float32) / 255.0
    g = a.mean(axis=2)
    g = (g - g.mean()) / (g.std() + 1e-6)
    return np.concatenate([g.ravel(), a.reshape(-1, 3).mean(axis=0)])


def digit_feat(img):
    a = np.asarray(img.convert("RGB")).astype(np.int16)
    lum = a.max(axis=2)
    thr = max(90, 0.72 * float(np.percentile(lum, 97)))
    white = lum > thr
    if white.sum() < 6:
        return None
    ys, xs = np.where(white)
    crop = Image.fromarray((white[ys.min():ys.max() + 1, xs.min():xs.max() + 1] * 255).astype(np.uint8))
    return (np.asarray(crop.resize((20, 20), Image.LANCZOS), dtype=np.float32) / 255.0).ravel()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="/tmp/cra-daily/runs/frames")
    ap.add_argument("--max", type=int, default=500)
    ap.add_argument("--k", type=int, default=8)
    a = ap.parse_args()

    z = np.load("data/badge_costs.npz")
    centers, costs = z["centers"], z["cost_by_cluster"]

    files = sorted(glob.glob(f"{a.frames}/**/*.jpg", recursive=True))
    files = files[:: max(1, len(files) // a.max)][: a.max]
    senses = Senses()
    feats, frame_of, slot_of, cost_of = [], [], [], []
    for f in files:
        img = np.asarray(Image.open(f).convert("RGB"))
        if img.shape[:2] != (1340, 800) or senses.read(img).get("elixir") is None:
            continue
        row_ok = True
        tmp = []
        for i, (cx, cy) in enumerate(SLOTS):
            tile = Image.fromarray(img[cy - 60:cy + 30, cx - 50:cx + 50])
            b = digit_feat(Image.fromarray(img[cy + BADGE[1]:cy + BADGE[3], cx + BADGE[0]:cx + BADGE[2]]))
            if b is None:
                row_ok = False
                break
            tmp.append((tile_feat(tile), int(costs[int(np.argmin(((centers - b) ** 2).sum(axis=1)))]), f, i))
        if not row_ok:
            continue
        for t, c, fr, i in tmp:
            feats.append(t)
            cost_of.append(c)
            frame_of.append(fr)
            slot_of.append(i)

    X = np.stack(feats)
    print(f"{len(frame_of)} tiles from {len(set(frame_of))} battle frames")
    km = KMeans(n_clusters=a.k, n_init=10, random_state=0).fit(X)
    lab = km.labels_

    # 1. cost purity per cluster
    print("\ncluster  n    cost mix (should be a single cost for every cluster)")
    impure = 0
    for c in range(a.k):
        idx = np.where(lab == c)[0]
        mix = {}
        for i in idx:
            mix[cost_of[i]] = mix.get(cost_of[i], 0) + 1
        dom = max(mix.values()) / len(idx)
        impure += dom < 0.9
        print(f"  C{c}  {len(idx):5d}   {sorted(mix.items())}   purity {100 * dom:.0f}%")
    print(f"impure clusters (>10% off-cost): {impure}/{a.k}")

    # 2. frame distinctness
    per = {}
    for i, f in enumerate(frame_of):
        per.setdefault(f, []).append(int(lab[i]))
    full = [v for v in per.values() if len(v) == 4]
    dist = sum(1 for v in full if len(set(v)) == 4)
    print(f"\nframes with 4 distinct clusters: {dist}/{len(full)} = {100 * dist / max(len(full), 1):.1f}%")


if __name__ == "__main__":
    main()
