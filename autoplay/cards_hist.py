"""Card identity from colour, luminance, and edge features of the card art."""
import glob
import os

import cv2
import numpy as np
from PIL import Image
from .cards import COST, DECK, COL_X, ROW_Y

BINS = 8
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSET_DIR = os.path.join(ROOT, "data", "card_assets_150")
ART_SIZE = 56

# Slugs whose display name is not plain Title Case (acronyms, punctuation, "The").
_DISPLAY_OVERRIDES = {
    "mini-pekka": "Mini P.E.K.K.A",
    "pekka": "P.E.K.K.A",
    "super-mini-pekka": "Super Mini P.E.K.K.A",
    "the-log": "The Log",
    "x-bow": "X-Bow",
}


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


def _asset_slug(name):
    return name.lower().replace(" ", "-").replace(".", "")


def _art_features(img):
    """Compare the card art itself, not the tile frame or affordability overlay."""
    w, h = img.size
    art = img.crop((int(w * 0.05), int(h * 0.04), int(w * 0.95), int(h * 0.78)))
    a = np.asarray(art.resize((ART_SIZE, ART_SIZE), Image.Resampling.BILINEAR))

    rgb = a.astype(np.float32) / 255.0
    quant = (rgb * (BINS - 1)).astype(np.int32)
    colour_idx = (quant[:, :, 0] * BINS * BINS + quant[:, :, 1] * BINS + quant[:, :, 2]).ravel()
    colour = np.bincount(colour_idx, minlength=BINS ** 3).astype(np.float32)
    colour /= colour.sum()

    grey = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32)
    luminance = np.histogram(grey, bins=32, range=(0, 256))[0].astype(np.float32)
    luminance /= luminance.sum()

    gx = cv2.Sobel(grey, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(grey, cv2.CV_32F, 0, 1, ksize=3)
    magnitude = cv2.magnitude(gx, gy)
    angle = (np.arctan2(gy, gx) + np.pi) % np.pi
    bins = (angle / np.pi * 8).astype(np.int32).clip(0, 7)
    gradient = np.bincount(bins.ravel(), weights=magnitude.ravel(), minlength=8).astype(np.float32)
    gradient /= gradient.sum() + 1e-9

    pixels = grey - grey.mean()
    pixels /= pixels.std() + 1e-6
    return colour, luminance, gradient, pixels


def _template_features(name, deck_img, col, row):
    path = os.path.join(ASSET_DIR, f"{_asset_slug(name)}.png")
    if os.path.exists(path):
        return _art_features(Image.open(path).convert("RGB"))
    crop = deck_img.crop((COL_X[col] - 72, ROW_Y[row] - 84, COL_X[col] + 72, ROW_Y[row] + 84))
    return _art_features(crop.convert("RGB"))


def build_art(deck_png):
    """Build templates from raw card art, falling back to the captured deck tiles."""
    deck_img = Image.open(deck_png).convert("RGB")
    return [(name, cost, _template_features(name, deck_img, col, row))
            for name, cost, col, row in DECK]


def available_card_slugs():
    """All shipped 150px card-art slugs (alphabetical). One template per file."""
    return sorted(os.path.splitext(os.path.basename(p))[0]
                  for p in glob.glob(os.path.join(ASSET_DIR, "*.png")))


def card_display_name(name):
    """Slug or display name -> canonical display name ('mini-pekka' -> 'Mini P.E.K.K.A')."""
    slug = _asset_slug(str(name))
    return _DISPLAY_OVERRIDES.get(slug, slug.replace("-", " ").title())


_ART_FEATURE_CACHE = {}


def _cached_asset_features(path):
    key = (path, os.path.getmtime(path))
    if key not in _ART_FEATURE_CACHE:
        _ART_FEATURE_CACHE[key] = _art_features(Image.open(path).convert("RGB"))
    return _ART_FEATURE_CACHE[key]


def build_art_from(names=None, costs=None):
    """Build (name, cost, features) templates for an explicit/open vocabulary of card assets.

    names=None builds all 120 assets.  Each entry may be a slug ('skeleton-army'), a display name
    ('Skeleton Army') or a mixed-case variant; templates always carry the canonical display name and the
    elixir cost from cards.COST (override with costs={name: cost}).  This is the campaign path: the
    random-deck mode can hand out any card, so restricting matching to the 8-card ladder deck made every
    decision a forced pick among cards that were not even in the hand.
    """
    if names is None:
        names = available_card_slugs()
    costs = costs or {}
    out, missing = [], []
    for raw in names:
        slug = _asset_slug(raw)
        path = os.path.join(ASSET_DIR, f"{slug}.png")
        if not os.path.exists(path):
            missing.append(raw)
            continue
        name = card_display_name(slug)
        cost = costs.get(name, costs.get(raw, COST.get(name, 0)))
        out.append((name, int(cost), _cached_asset_features(path)))
    if missing:
        raise ValueError(f"no card asset for: {', '.join(map(str, missing))}")
    return out


def _feature_score(a, b):
    return (0.25 * float(np.minimum(a[0], b[0]).sum())
            + 0.25 * float(np.minimum(a[1], b[1]).sum())
            + 0.25 * float(np.minimum(a[2], b[2]).sum())
            + 0.25 * float((a[3] * b[3]).mean()))


def score_matrix_art(img, tpl, centres, cy, hw, hh):
    """Score battle-hand crops against raw card art using colour, luminance, edges, and shape."""
    queries = [_art_features(img.crop((cx - hw, cy - hh, cx + hw, cy + hh)).convert("RGB"))
               for cx in centres]
    return np.array([[_feature_score(query, template[2]) for template in tpl]
                     for query in queries], dtype=np.float32)


def slot_margins(S, idx):
    """Per-slot score lead over the best alternative card."""
    out = []
    for i, j in enumerate(idx):
        other = max((S[i, k] for k in range(S.shape[1]) if k != j), default=0.0)
        out.append(float(S[i, j] - other))
    return out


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
    if n_cards > 13:
        # Open vocabulary (120 cards): 120P4 is ~197M, so enumerate is impossible. Use the exact
        # assignment solver instead. The runner-up is the best assignment forced to differ on at least one
        # slot: banning each chosen pair in turn is exact (any other assignment differs somewhere).
        from scipy.optimize import linear_sum_assignment

        def solve(matrix):
            rows, cols = linear_sum_assignment(-matrix)
            idx = [0] * n_slots
            for r, c in zip(rows, cols):
                idx[int(r)] = int(c)
            return idx, float(matrix[np.arange(n_slots), idx].sum())

        best, best_score = solve(S)
        second = -1e18
        for i in range(n_slots):
            blocked = S.copy()
            blocked[i, best[i]] = -1e9
            _, val = solve(blocked)
            second = max(second, val)
        return best, float(best_score), float(second)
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
