"""Card identity by colour-histogram matching (robust to crop framing)."""
import numpy as np
from PIL import Image
from .cards import DECK, COL_X, ROW_Y

BINS = 8


def hist(img, cx, cy, hw, hh):
    c = img.crop((int(cx - hw), int(cy - hh), int(cx + hw), int(cy + hh))).convert("RGB")
    a = np.asarray(c).astype(int)
    # drop the outer 15% to survive framing differences
    h, w, _ = a.shape
    a = a[int(h * .15):int(h * .85), int(w * .15):int(w * .85)]
    q = (a // (256 // BINS)).clip(0, BINS - 1)
    idx = q[:, :, 0] * BINS * BINS + q[:, :, 1] * BINS + q[:, :, 2]
    hgram = np.bincount(idx.ravel(), minlength=BINS ** 3).astype(float)
    return hgram / hgram.sum()


def build(deck_png):
    img = Image.open(deck_png)
    out = []
    for name, cost, col, row in DECK:
        out.append((name, cost, hist(img, COL_X[col], ROW_Y[row], 72, 84)))
    return out


def match(img, tpl, cx, cy, hw, hh):
    v = hist(img, cx, cy, hw, hh)
    scores = sorted(((float(np.minimum(v, t[2]).sum()), t[0], t[1]) for t in tpl), reverse=True)
    return scores[0], scores[1]


def score_matrix(img, tpl, centres, cy, hw, hh):
    """S[i][j] = histogram-intersection score of slot i against card j. Rows = slots, cols = cards."""
    return np.array([[float(np.minimum(hist(img, cx, cy, hw, hh), t[2]).sum()) for t in tpl]
                     for cx in centres], dtype=np.float32)


def assign(S):
    """Best INJECTIVE slot -> card assignment, with the frame's own confidence.

    A deck holds one copy of each card, so a real hand can never show the same card twice. Reading slots
    independently throws that away and produces exactly the duplicate hands the probes kept logging
    ('Knight, Knight, Knight, Knight'). Choosing the best injective assignment makes duplicates impossible by
    construction: 8*7*6*5 = 1680 permutations for a 4-slot hand out of an 8-card deck.

    Returns (indices, total_score, runner_up_score). The gap between the two is the only honest measure of how
    much the decoder committed to THIS hand: a frame whose best assignment scores 0.5 out of 4.0 with a runner-up
    at 0.45 is a guess, and saying so is better than emitting four confident-looking names.
    """
    import itertools
    n_slots, n_cards = S.shape
    if n_cards < n_slots:
        # Degenerate deck (fewer cards than slots): keep the per-slot argmax instead of crashing every frame.
        idx = [int(S[i].argmax()) for i in range(n_slots)]
        return idx, float(sum(S[i, j] for i, j in enumerate(idx))), float("nan")
    best_score, best = -1e18, None
    second = -1e18
    for perm in itertools.permutations(range(n_cards), n_slots):
        s = 0.0
        for i, j in enumerate(perm):
            s += S[i, j]
        if s > best_score:
            second = best_score
            best_score, best = s, perm
        elif s > second:
            second = s
    assert best is not None
    return list(best), float(best_score), float(second)


if __name__ == "__main__":
    tpl = build("/Volumes/Mac_extended2/study/gesture/deck1.png")
    deck = Image.open("/Volumes/Mac_extended2/study/gesture/deck1.png")
    print("self-check (should score ~1.0 on the matching card):")
    for c in range(4):
        b, s = match(deck, tpl, COL_X[c], ROW_Y[0], 72, 84)
        print(f"  deck r1c{c}: {b[1]:<16} {b[0]:.3f} (2nd {s[1]} {s[0]:.3f})")

    for f in ("last_try.png", "tut_final.png"):
        img = Image.open(f"/Volumes/Mac_extended2/study/gesture/{f}")
        print(f"\n{f} hand:")
        for label, cy, hw, hh in (("A", 1190, 68, 78), ("B", 1200, 60, 70)):
            row = []
            for cx in (272, 414, 556, 698):
                b, s = match(img, tpl, cx, cy, hw, hh)
                row.append(f"{b[1][:10]}({b[0]:.2f}/{b[0]-s[0]:+.2f})")
            print(f"  geom {label} cy={cy} hw={hw},{hh}: " + " | ".join(row))
