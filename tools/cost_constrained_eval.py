"""Cost-constrained hand identity: does the badge break the Fireball collapse?

The art matcher names Fireball in 93% of hands because its bright art scores well on almost anything. The badge
bitmap clusters cleanly into the deck's four cost groups (proportions 0.448/0.219/0.213/0.120 against the 2:2:3:1
the deck implies), so cost is a reliable, independent constraint: a cost-5 badge can only be the Giant.

This measures what that constraint buys. Each slot gets (a) a badge cluster, mapped to a cost by the majority
art-name inside that cluster, and (b) art scores restricted to cards of that cost. The assignment stays injective, so
duplicates are still impossible. Reported side by side with the unconstrained matcher.

    python tools/cost_constrained_eval.py --max 300
"""
import argparse
import glob

import numpy as np
from PIL import Image
from sklearn.cluster import KMeans

from autoplay import cards, cards_hist
from autoplay.senses import SLOTS, Senses

BADGE = (-20, 46, 20, 78)
COST = {n: c for n, c, _, _ in cards.DECK}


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
    deck_img = Image.open("autoplay/deck1.png").convert("RGB")
    tpl = [cards_hist._template_features(n, deck_img, c, r) for n, _, c, r in cards.DECK]
    names = [n for n, _, _, _ in cards.DECK]
    senses = Senses()

    frames = []
    for f in files:
        img = np.asarray(Image.open(f).convert("RGB"))
        if img.shape[:2] != (1340, 800):
            continue
        if senses.read(img).get("elixir") is None:
            continue
        crops, badges, S = [], [], []
        for cx, cy in SLOTS:
            crops.append(Image.fromarray(img[cy - 78:cy + 78, cx - 70:cx + 70]))
            badges.append(digit_feat(Image.fromarray(img[cy + BADGE[1]:cy + BADGE[3], cx + BADGE[0]:cx + BADGE[2]])))
            S.append([cards_hist._feature_score(cards_hist._art_features(crops[-1]), t) for t in tpl])
        frames.append({"crops": crops, "badges": badges, "S": np.array(S, dtype=np.float32)})

    keep = [i for i, fr in enumerate(frames) if all(b is not None for b in fr["badges"])]
    print(f"{len(frames)} battle frames, {len(keep)} with all four badges")
    frames = [frames[i] for i in keep]

    km = KMeans(n_clusters=4, n_init=10, random_state=0).fit(np.stack([b for fr in frames for b in fr["badges"]]))
    lab_all = km.labels_
    ptr = 0
    for fr in frames:
        fr["badge_c"] = lab_all[ptr:ptr + 4]
        ptr += 4

    # Label each badge cluster with a cost by majority art-name inside it.
    votes = {c: {} for c in range(4)}
    for fr in frames:
        for slot, c in enumerate(fr["badge_c"]):
            nm = names[int(np.argmax(fr["S"][slot]))]
            votes[c][nm] = votes[c].get(nm, 0) + 1
    mapping = {}
    for c, v in votes.items():
        best = max(v.items(), key=lambda kv: kv[1])[0]
        mapping[c] = COST[best]
        print(f"  badge cluster {c}: art-majority {best} (cost {COST[best]}), "
              f"top3 {sorted(v.items(), key=lambda kv: -kv[1])[:3]}")

    by_cost = {}
    for n in names:
        by_cost.setdefault(COST[n], []).append(n)

    def run(constrained):
        distinct, gated, picked = 0, 0, {}
        for fr in frames:
            S = fr["S"].copy()
            if constrained:
                for slot, c in enumerate(fr["badge_c"]):
                    ok = COST_CAND[mapping[c]] if mapping[c] in COST_CAND else []
                    for j, n in enumerate(names):
                        if n not in ok:
                            S[slot, j] = -9.9
            idx, _, _ = cards_hist.assign(S)
            mins = []
            for slot, ch in enumerate(idx):
                others = [S[slot, j] for j in range(S.shape[1]) if j != ch]
                mins.append(S[slot, ch] - max(others))
            distinct += len(set(int(i) for i in idx)) == 4
            gated += min(mins) >= 0.12
            for ch in idx:
                picked[names[int(ch)]] = picked.get(names[int(ch)], 0) + 1
        n = len(frames)
        return distinct / n, gated / n, picked

    global COST_CAND
    COST_CAND = {c: set(v) for c, v in by_cost.items()}

    for label, constrained in (("raw       ", False), ("cost-aware", True)):
        d, g, picked = run(constrained)
        top = sorted(picked.items(), key=lambda kv: -kv[1])[:4]
        print(f"{label}: 4-distinct {100 * d:5.1f}%   gate>=0.12 {100 * g:5.1f}%   "
              f"most-named {', '.join(f'{k}={v}' for k, v in top)}")


if __name__ == "__main__":
    main()
