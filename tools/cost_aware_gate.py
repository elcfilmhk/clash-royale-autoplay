"""The payoff test: hand identity with the labelled cost badge as a hard constraint.

data/badge_costs.npz holds four badge centroids whose costs were read off the cluster sheet (2,4,3,5 - the four deck
cost groups, in cluster order) and whose cluster sizes reproduce the deck's 2:2:3:1 proportions within 0.07. That
makes cost a labelled, verifiable signal, unlike the art matcher it is meant to constrain.

Each slot: nearest badge centroid -> cost -> candidate cards are those of that cost. The art matcher then ranks
only within that group, and the assignment stays injective. Reported against the same matcher with no cost hint.

    python tools/cost_aware_gate.py --max 300
"""
import argparse
import glob
import os

import numpy as np
from PIL import Image

from autoplay import cards, cards_hist
from autoplay.senses import SLOTS, Senses

BADGE = (-20, 46, 20, 78)
COST = {n: c for n, c, _, _ in cards.DECK}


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
    ap.add_argument("--max", type=int, default=300)
    a = ap.parse_args()

    z = np.load("data/badge_costs.npz")
    centers, costs = z["centers"], z["cost_by_cluster"]

    files = sorted(glob.glob(f"{a.frames}/**/*.jpg", recursive=True))
    files = files[:: max(1, len(files) // a.max)][: a.max]
    deck_img = Image.open("autoplay/deck1.png").convert("RGB")
    tpl = [cards_hist._template_features(n, deck_img, c, r) for n, _, c, r in cards.DECK]
    names = [n for n, _, _, _ in cards.DECK]
    by_cost = {}
    for n in names:
        by_cost.setdefault(COST[n], []).append(n)
    senses = Senses()

    stats = {"with_cost": [0, 0, {}], "without": [0, 0, {}]}
    for f in files:
        img = np.asarray(Image.open(f).convert("RGB"))
        if img.shape[:2] != (1340, 800) or senses.read(img).get("elixir") is None:
            continue
        S = []
        slot_cost = []
        ok = True
        for cx, cy in SLOTS:
            # Tighter than the tile: the tile includes the card border and the elixir badge, which dilutes the art
            # histogram with the same colours on every card. CROP env var makes the window a variable to measure.
            hw, top, bot = int(os.environ.get("CROP_HW", 70)), int(os.environ.get("CROP_TOP", 78)), int(os.environ.get("CROP_BOT", 78))
            crop = Image.fromarray(img[cy - top:cy + bot, cx - hw:cx + hw])
            S.append([cards_hist._feature_score(cards_hist._art_features(crop), t) for t in tpl])
            b = digit_feat(Image.fromarray(img[cy + BADGE[1]:cy + BADGE[3], cx + BADGE[0]:cx + BADGE[2]]))
            if b is None:
                ok = False
                break
            slot_cost.append(int(costs[int(np.argmin(((centers - b) ** 2).sum(axis=1)))]))
        if not ok:
            continue
        S = np.array(S, dtype=np.float32)

        for key in ("with_cost", "without"):
            M = S.copy()
            if key == "with_cost":
                for slot, c in enumerate(slot_cost):
                    for j, n in enumerate(names):
                        if COST[n] != c:
                            M[slot, j] = -9.0
            idx, _, _ = cards_hist.assign(M)
            mins = []
            for slot, ch in enumerate(idx):
                others = [M[slot, j] for j in range(len(names)) if j != ch and M[slot, j] > -8]
                # A slot with ONE legal candidate is certain, not ambiguous: scoring that as margin 0 made every
                # cost-5 (Giant) slot look like a coin flip and drove the cost-aware gate to 0%.
                mins.append(M[slot, ch] - max(others) if others else 1.0)
            st = stats[key]
            st[0] += 1
            st[1] += min(mins) >= 0.12
            for ch in idx:
                st[2][names[int(ch)]] = st[2].get(names[int(ch)], 0) + 1

    for key in ("without", "with_cost"):
        n, g, picked = stats[key]
        if not n:
            continue
        top = sorted(picked.items(), key=lambda kv: -kv[1])[:5]
        print(f"{key:10s}: n={n}  gate>=0.12 {100 * g / n:5.1f}%  "
              f"most-named {', '.join(f'{k}={v}' for k, v in top)}")
    print("\nchance level, each card should appear in ~50% of hands (4 slots of 8 cards)")


if __name__ == "__main__":
    main()
