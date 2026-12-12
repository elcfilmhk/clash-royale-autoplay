"""Does brightness normalisation rescue hand identity?

The hand crops are the bot's own view, dumped at CRA_DUMP=1. The current decoder scores raw colour art, and its
margins sit at 0.02-0.04 against a 0.12 gate - ambiguous almost always. Two candidate causes:

  * STATE: an unaffordable card is drawn greyed and darkened, so the same art lands far from its own template.
  * FEATURES: colour histograms may simply not separate these eight cards at 140x156 px.

This tool separates them. Every battle frame is scored twice against the official card art:

  RAW  - autoplay.cards_hist._art_features (colour + luminance + edges), i.e. what ships today
  NORM - grey, per-crop z-scored (mean 0, sd 1), 24x24: brightness and contrast are divided out, so a greyed card
         and its lit version project to nearly the same vector

Both use the same injective assignment (cards_hist.assign), so the comparison is like-for-like. Reports the margin
distribution and the share of frames that clear the 0.12 gate.

    python tools/hand_state_norm_eval.py --frames /tmp/cra-daily/runs/frames --max 600
"""
import argparse
import glob
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from autoplay import cards, cards_hist                        # noqa: E402
from autoplay.cards_hist import _art_features, assign, _asset_slug, ASSET_DIR  # noqa: E402
from autoplay.senses import Senses, SLOTS                     # noqa: E402

HW, HH = 70, 78


def norm_feat(im):
    """State-invariant descriptor: grey, z-scored, so exposure and the greyed-out overlay are divided out."""
    g = np.asarray(im.convert("L").resize((24, 24)), dtype=np.float32)
    g -= g.mean()
    s = g.std()
    return (g / s).ravel() if s > 1e-6 else g.ravel()


def corr(a, b):
    return float((a * b).mean())


def score_matrix(crop, tpl_raw, tpl_norm, mode):
    if mode == "raw":
        q = _art_features(crop)
        return np.array([[cards_hist._feature_score(q, t) for t in tpl_raw]], dtype=np.float32)
    q = norm_feat(crop)
    return np.array([[corr(q, t) for t in tpl_norm]], dtype=np.float32)


def margins(S):
    """Per-slot margin = best score minus best OTHER score for that slot; assignment-consistent via assign()."""
    idx, total, runner = assign(S)
    m = []
    for slot, chosen in enumerate(idx):
        others = [S[slot, j] for j in range(S.shape[1]) if j != chosen]
        m.append(float(S[slot, chosen] - max(others)))
    return idx, m, float(total - runner)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="/tmp/cra-daily/runs/frames")
    ap.add_argument("--max", type=int, default=600)
    a = ap.parse_args()

    files = sorted(glob.glob(os.path.join(a.frames, "**", "*.jpg"), recursive=True))
    if not files:
        raise SystemExit("no frames")
    files = files[:: max(1, len(files) // a.max)][: a.max]

    deck_img = Image.open(os.path.join(ROOT, "autoplay", "deck1.png")).convert("RGB")
    tpl_raw = [cards_hist._template_features(n, deck_img, c, r) for n, _, c, r in cards.DECK]
    tpl_norm = []
    for n, _, _, _ in cards.DECK:
        p = os.path.join(ASSET_DIR, f"{_asset_slug(n)}.png")
        tpl_norm.append(norm_feat(Image.open(p).convert("RGB")) if os.path.exists(p) else None)
    keep = [i for i, t in enumerate(tpl_norm) if t is not None]
    tpl_raw = [tpl_raw[i] for i in keep]
    tpl_norm = [tpl_norm[i] for i in keep]
    deck_names = [cards.DECK[i][0] for i in keep]
    print(f"templates from official art: {len(keep)}/{len(cards.DECK)} {deck_names}")

    senses = Senses()
    res = {"raw": [], "norm": []}
    battle = 0
    for f in files:
        try:
            img = np.asarray(Image.open(f).convert("RGB"))
        except Exception:
            continue
        if img.shape[:2] != (1340, 800):
            continue
        state = senses.read(img)
        if state.get("elixir") is None:           # not a battle frame: result screen, lobby, animation
            continue
        battle += 1
        crops = [Image.fromarray(img[cy - HH:cy + HH, cx - HW:cx + HW]) for cx, cy in SLOTS]
        for mode in ("raw", "norm"):
            S = np.vstack([score_matrix(c, tpl_raw, tpl_norm, mode) for c in crops])
            idx, m, gap = margins(S)
            res[mode].append({"min_margin": min(m), "mean_margin": float(np.mean(m)), "gap": gap,
                              "names": [cards.DECK[i][0] for i in idx]})

    print(f"{battle} battle frames of {len(files)} sampled")
    for mode in ("raw", "norm"):
        r = res[mode]
        if not r:
            continue
        mm = np.array([x["min_margin"] for x in r])
        print(f"{mode:5s}: mean min-margin {mm.mean():+.3f}  median {np.median(mm):+.3f}  "
              f"frames>=0.12 {int((mm >= 0.12).sum())}/{len(mm)} ({100 * (mm >= 0.12).mean():.1f}%)  "
              f"mean gap {np.mean([x['gap'] for x in r]):+.3f}")
        for k in sorted({n for x in r for n in x["names"]}):
            share = np.mean([k in x["names"] for x in r])
            print(f"    {k:<16} appears in {100 * share:5.1f}% of hands")


if __name__ == "__main__":
    main()
