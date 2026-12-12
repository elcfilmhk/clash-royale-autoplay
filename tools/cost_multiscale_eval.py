"""Within-cost discrimination: align the hand tile's art region with the card asset.

The cost badge already narrows a slot to 2-3 candidate cards, but Fireball is still named in 94% of hands where
chance is 50%. The remaining error is inside a cost group, and the likely cause is framing: the hand shows a
zoomed, badge-overlaid tile (140x156) while the templates are full card art (150x180), so a single fixed crop
window compares different parts of the picture.

This searches a few art windows on both sides and takes the best agreement, then re-measures the gate with the
cost constraint on. Nothing in the bot changes; this only measures whether the alignment explains the error.

    python tools/cost_multiscale_eval.py --max 300
"""
import argparse
import glob
import itertools

import numpy as np
from PIL import Image
from sklearn.cluster import KMeans

from autoplay import cards, cards_hist
from autoplay.senses import SLOTS, Senses

BADGE = (-20, 46, 20, 78)
COST = {n: c for n, c, _, _ in cards.DECK}
ART = cards_hist.ART_SIZE
# (x0, x1, y0, y1) as fractions of the image: the assets and the hand tile are framed differently, so search.
WINDOWS = [(0.05, 0.95, 0.04, 0.78), (0.10, 0.90, 0.06, 0.72),
           (0.02, 0.98, 0.02, 0.84), (0.08, 0.92, 0.10, 0.70)]


def feats(img, win):
    """Window crop -> the project's own art features, so only the FRAMING changes between this and the baseline.

    An earlier version of this file also divided out brightness; that made every card look like Goblins and every
    badge cluster vote cost 2, so the cost constraint pinned all four slots to the same two cards and the gate went
    to 0%. Brightness normalisation is a separate question from alignment and must not be changed at the same time.
    """
    w, h = img.size
    x0, x1, y0, y1 = win
    return cards_hist._art_features(img.crop((int(w * x0), int(h * y0), int(w * x1), int(h * y1))))


def digit_feat(img):
    a = np.asarray(img.convert("RGB")).astype(np.int16)
    white = (a[:, :, 0] > 190) & (a[:, :, 1] > 190) & (a[:, :, 2] > 190)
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

    files = sorted(glob.glob(f"{a.frames}/**/*.jpg", recursive=True))
    files = files[:: max(1, len(files) // a.max)][: a.max]
    names = [n for n, _, _, _ in cards.DECK]

    tpl = {}
    for n in names:
        p = f"data/card_assets_150/{cards_hist._asset_slug(n)}.png"
        img = Image.open(p).convert("RGB")
        tpl[n] = [feats(img, w) for w in WINDOWS]

    senses = Senses()
    frames = []
    for f in files:
        img = np.asarray(Image.open(f).convert("RGB"))
        if img.shape[:2] != (1340, 800) or senses.read(img).get("elixir") is None:
            continue
        crops, badges = [], []
        for cx, cy in SLOTS:
            crops.append(Image.fromarray(img[cy - 78:cy + 78, cx - 70:cx + 70]))
            badges.append(digit_feat(Image.fromarray(img[cy + BADGE[1]:cy + BADGE[3], cx + BADGE[0]:cx + BADGE[2]])))
        if any(b is None for b in badges):
            continue
        frames.append({"crops": crops, "badges": badges})
    print(f"{len(frames)} battle frames with four badges")

    km = KMeans(n_clusters=4, n_init=10, random_state=0).fit(np.stack([b for fr in frames for b in fr["badges"]]))
    ptr = 0
    for fr in frames:
        fr["badge_c"] = km.labels_[ptr:ptr + 4]
        ptr += 4

    # cost of each badge cluster = the cost whose art fits best inside it (majority over slots, max over windows)
    votes = {c: {} for c in range(4)}
    for fr in frames:
        for slot, bc in enumerate(fr["badge_c"]):
            best, bn = -9, None
            for n in names:
                v = max(cards_hist._feature_score(feats(fr["crops"][slot], w), t) for w in WINDOWS for t in tpl[n])
                if v > best:
                    best, bn = v, n
            votes[bc][bn] = votes[bc].get(bn, 0) + 1
    mapping = {c: COST[max(v.items(), key=lambda kv: kv[1])[0]] for c, v in votes.items()}
    print("badge -> cost:", mapping, {c: max(v.items(), key=lambda kv: kv[1])[0] for c, v in votes.items()})

    by_cost = {}
    for n in names:
        by_cost.setdefault(COST[n], []).append(n)

    def gate(constrained):
        ok = 0
        picked = {}
        for fr in frames:
            S = np.full((4, len(names)), -9.0, dtype=np.float32)
            for slot, crop in enumerate(fr["crops"]):
                allowed = set(by_cost.get(mapping[fr["badge_c"][slot]], names)) if constrained else set(names)
                for j, n in enumerate(names):
                    if n not in allowed:
                        continue
                    S[slot, j] = max(cards_hist._feature_score(feats(crop, w), t) for w in WINDOWS for t in tpl[n])
            idx, _, _ = cards_hist.assign(S)
            mins = []
            for slot, ch in enumerate(idx):
                others = [S[slot, j] for j in range(len(names)) if j != ch and S[slot, j] > -8]
                mins.append(S[slot, ch] - max(others) if others else 0.0)
            ok += min(mins) >= 0.12
            for ch in idx:
                picked[names[int(ch)]] = picked.get(names[int(ch)], 0) + 1
        n = len(frames)
        top = sorted(picked.items(), key=lambda kv: -kv[1])[:4]
        return ok / n, top

    for label, c in (("multiscale, cost-aware   ", True), ("multiscale, unconstrained", False)):
        g, top = gate(c)
        print(f"{label}: gate>=0.12 {100 * g:5.1f}%   most-named {', '.join(f'{k}={v}' for k, v in top)}")


if __name__ == "__main__":
    main()
