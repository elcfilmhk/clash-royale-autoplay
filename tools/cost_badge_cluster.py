"""Read the cost badge without OCR: cluster the digit bitmaps and test them against the deck's own proportions.

Apple Vision reads the 40x32 badge at 2/40 slots - too small, too low-contrast. But the badge is drawn identically
on every card, so the DIGIT BITMAP is a cheap, high-signal feature: threshold the white pixels inside the purple
teardrop and cluster.

The deck gives a label-free check. Its costs are 2, 2, 3, 3, 4, 4, 4, 5 (Goblins, Spear Goblins, Archers, Minions,
Fireball, Mini P.E.K.K.A, Musketeer, Giant), and every card is equally likely to be in hand, so the four cost groups
should appear in the ratio 2:2:3:1. If the clusters do not reproduce that ratio, the "digit" being clustered is
something else (a reflection, the badge rim, a damage flash) and the signal is not there.

    python tools/cost_badge_cluster.py --max 400
"""
import argparse
import glob

import numpy as np
from PIL import Image, ImageDraw
from sklearn.cluster import KMeans

from autoplay.senses import SLOTS, Senses

BADGE = (-20, 46, 20, 78)
EXPECT = {2: 2, 3: 2, 4: 3, 5: 1}


def digit_feat(img):
    """White digit inside the purple badge -> 20x20 binary, aspect preserved."""
    # Adaptive threshold, not a fixed 190: a greyed (unaffordable) card dims the whole badge, so a fixed cut
    # splits one digit into a lit cluster and a grey cluster - k=5 produced two separate "4" centroids.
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
    ap.add_argument("--max", type=int, default=400)
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--labels", default="", help="cost in SHEET order (by cluster size desc), e.g. 2,4,3,5")
    ap.add_argument("--write", action="store_true", help="save centroids+costs to data/badge_costs.npz")
    a = ap.parse_args()

    files = sorted(glob.glob(f"{a.frames}/**/*.jpg", recursive=True))
    files = files[:: max(1, len(files) // a.max)][: a.max]
    senses = Senses()
    feats, meta = [], []
    for f in files:
        img = np.asarray(Image.open(f).convert("RGB"))
        if img.shape[:2] != (1340, 800):
            continue
        if senses.read(img).get("elixir") is None:
            continue
        for i, (cx, cy) in enumerate(SLOTS):
            x0, y0, x1, y1 = cx + BADGE[0], cy + BADGE[1], cx + BADGE[2], cy + BADGE[3]
            v = digit_feat(Image.fromarray(img[y0:y1, x0:x1]))
            if v is not None:
                feats.append(v)
                meta.append((f, i))

    if not feats:
        raise SystemExit("no badges found")
    X = np.stack(feats)
    km = KMeans(n_clusters=a.k, n_init=10, random_state=0).fit(X)
    sizes = np.bincount(km.labels_, minlength=a.k)
    print(f"{len(feats)} badges from {len({m[0] for m in meta})} battle frames -> cluster sizes {sizes.tolist()}")
    order = np.argsort(-sizes)
    if a.k != 4:
        print("cluster sizes:", sizes.tolist(), "(proportion test only defined for the four deck costs)")
        order = np.argsort(-np.bincount(km.labels_, minlength=a.k))
        sheet = Image.new("RGB", (a.k * 90, 110), (20, 20, 20))
        d = ImageDraw.Draw(sheet)
        for j, c in enumerate(order):
            mean_img = (km.cluster_centers_[c].reshape(20, 20) * 255).astype(np.uint8)
            sheet.paste(Image.fromarray(mean_img).convert("RGB").resize((80, 80), Image.NEAREST), (j * 90 + 5, 5))
            d.text((j * 90 + 8, 90), f"C{c} n={sizes[c]}", fill=(255, 255, 0))
        sheet.save("shots/badge_clusters.png")
        print("sheet -> shots/badge_clusters.png")
        return
    obs = sizes[order] / sizes.sum()
    exp = np.array([EXPECT[c] for c in (4, 2, 3, 5)], dtype=float) / sum(EXPECT.values())
    print("observed proportions:", np.round(obs, 3).tolist())
    print("deck expectation    :", np.round(exp, 3).tolist(), " (cost4, cost2, cost3, cost5)")
    print(f"max abs deviation: {np.abs(obs - exp).max():.3f}")

    sheet = Image.new("RGB", (a.k * 90, 110), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    for j, c in enumerate(order):
        idx = np.where(km.labels_ == c)[0]
        mean_img = (km.cluster_centers_[c].reshape(20, 20) * 255).astype(np.uint8)
        sheet.paste(Image.fromarray(mean_img).convert("RGB").resize((80, 80), Image.NEAREST), (j * 90 + 5, 5))
        d.text((j * 90 + 8, 90), f"C{c} n={len(idx)}", fill=(255, 255, 0))
    sheet.save("shots/badge_clusters.png")
    print("sheet -> shots/badge_clusters.png")
    if a.write and a.labels:
        costs = [int(x) for x in a.labels.split(",")]
        if len(costs) != a.k:
            raise SystemExit(f"--labels needs {a.k} values")
        np.savez_compressed("data/badge_costs.npz",
                            centers=km.cluster_centers_,
                            cost_by_cluster=np.array([costs[list(order).index(c)] for c in range(a.k)]))
        print("saved data/badge_costs.npz with cost_by_cluster", [costs[list(order).index(c)] for c in range(a.k)])


if __name__ == "__main__":
    main()
