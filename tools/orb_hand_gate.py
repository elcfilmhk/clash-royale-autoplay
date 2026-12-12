"""Does keypoint matching (ORB) beat colour histograms on hand identity?

Colour histograms failed the within-cost test: Archers vs Minions, or Fireball vs Mini P.E.K.K.A vs Musketeer, are
too similar in colour makeup, and tightening the crop made it worse (gate 2.5% -> 0.0%). The deck screen is matched
with ORB against official art in tools/match_cards.py, and ORB is invariant to scale and lighting - exactly the two
things that vary between a battle tile and a storefront asset.

This scores each hand slot against the eight assets by the number of good ORB matches, keeps the assignment
injective, and reports how often every slot has a clear winner (margin >= MIN_GAP matches), with and without the
cost badge constraint.

    python tools/orb_hand_gate.py --max 200
"""
import argparse
import glob

import cv2
import numpy as np
from PIL import Image

from autoplay import cards, cards_hist
from autoplay.senses import SLOTS, Senses

BADGE = (-20, 46, 20, 78)
COST_OF = {n: c for n, c, _, _ in cards.DECK}


def orb_desc(img):
    orb = cv2.ORB_create(nfeatures=500)
    a = np.asarray(img.convert("L"))
    kp, des = orb.detectAndCompute(a, None)
    return des


def good_matches(d1, d2, ratio=0.75):
    if d1 is None or d2 is None or len(d1) < 2 or len(d2) < 2:
        return 0
    bf = cv2.BFMatcher(cv2.NORM_HAMMING)
    try:
        m = bf.knnMatch(d1, d2, k=2)
    except cv2.error:
        return 0
    return sum(1 for pair in m if len(pair) == 2 and pair[0].distance < ratio * pair[1].distance)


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
    ap.add_argument("--max", type=int, default=200)
    ap.add_argument("--min-gap", type=int, default=3, help="matches by which the winner must beat the runner-up")
    a = ap.parse_args()

    z = np.load("data/badge_costs.npz")
    centers, costs = z["centers"], z["cost_by_cluster"]

    names = [n for n, _, _, _ in cards.DECK]
    desc = {}
    for n in names:
        p = f"data/card_assets_150/{cards_hist._asset_slug(n)}.png"
        desc[n] = orb_desc(Image.open(p).convert("RGB"))

    files = sorted(glob.glob(f"{a.frames}/**/*.jpg", recursive=True))
    files = files[:: max(1, len(files) // a.max)][: a.max]
    senses = Senses()
    res = {"free": [0, 0], "cost": [0, 0]}
    for f in files:
        img = np.asarray(Image.open(f).convert("RGB"))
        if img.shape[:2] != (1340, 800) or senses.read(img).get("elixir") is None:
            continue
        S, slot_cost, ok = [], [], True
        for cx, cy in SLOTS:
            crop = Image.fromarray(img[cy - 66:cy + 40, cx - 56:cx + 56])
            d = orb_desc(crop)
            S.append([good_matches(d, desc[n]) for n in names])
            b = digit_feat(Image.fromarray(img[cy + BADGE[1]:cy + BADGE[3], cx + BADGE[0]:cx + BADGE[2]]))
            if b is None:
                ok = False
                break
            slot_cost.append(int(costs[int(np.argmin(((centers - b) ** 2).sum(axis=1)))]))
        if not ok:
            continue
        S = np.array(S, dtype=np.float32)

        for key in ("free", "cost"):
            M = S.copy()
            if key == "cost":
                for slot, c in enumerate(slot_cost):
                    for j, n in enumerate(names):
                        if COST_OF[n] != c:
                            M[slot, j] = -1
            # greedy injective assignment on ORB match counts
            idx, used = [], set()
            for slot in range(4):
                order = np.argsort(M[slot])[::-1]
                pick = next((j for j in order if int(j) not in used), int(order[0]))
                idx.append(int(pick))
                used.add(pick)
            gaps = []
            for slot, ch in enumerate(idx):
                rest = [M[slot, j] for j in range(len(names)) if j != ch and M[slot, j] >= 0]
                gaps.append(M[slot, ch] - max(rest) if rest else 99)
            res[key][0] += 1
            res[key][1] += min(gaps) >= a.min_gap

    for key in ("free", "cost"):
        n, g = res[key]
        if n:
            print(f"{key:5s}: n={n}  every slot clears a {a.min_gap}-match lead: {100 * g / n:5.1f}%")


if __name__ == "__main__":
    main()
