"""How much identity actually survives when a card becomes a 140x156 hand tile?

Renders each deck card exactly the way the screen shows it (art box, resize to the tile's art region, greyed variant,
level badge, blur) and measures how separable the eight become. This answers "why not 100%" with numbers rather than
opinion: whatever is lost here cannot be recovered by a bigger network.

    python tools/separable_check.py
"""
import itertools
import json

import cv2
import numpy as np
from PIL import Image

TILE_W, TILE_H = 140, 156
ART = (0.04, 0.05, 0.78, 0.95)


def art_box(img):
    h, w = img.shape[:2]
    t, l, b, r = ART
    return img[int(h * t):int(h * b), int(w * l):int(w * r)]


def feat(img):
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY) if img.ndim == 3 else img
    g = cv2.resize(g, (48, 48), interpolation=cv2.INTER_AREA)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    m = cv2.magnitude(gx, gy)
    m = (m - m.mean()) / (m.std() + 1e-6)
    return m.ravel() / np.linalg.norm(m.ravel())


def render(asset, grey=False, badge=True):
    a = np.asarray(Image.open(asset).convert("RGB"))
    a = art_box(a)
    a = cv2.resize(a, (int(TILE_W * 0.90), int(TILE_H * 0.74)), interpolation=cv2.INTER_AREA)
    canvas = np.full((TILE_H, TILE_W, 3), 28, np.uint8)
    h, w = a.shape[:2]
    canvas[8:8 + h, 8:8 + w] = a
    if grey:
        g = cv2.cvtColor(canvas, cv2.COLOR_RGB2GRAY)
        canvas = np.stack([(g * 0.8).astype(np.uint8)] * 3, -1)
    if badge:
        cv2.circle(canvas, (14, 14), 8, (235, 235, 235), -1, cv2.LINE_AA)
        cv2.circle(canvas, (14, 14), 8, (60, 60, 60), 1, cv2.LINE_AA)
    canvas = cv2.GaussianBlur(canvas, (3, 3), 0.6)
    return canvas


def main():
    cards = json.load(open("data/decks.json"))["decks"]["spear-giant"]["cards"]
    slugs = [c.lower().replace(" ", "-").replace(".", "").replace("é", "e") for c in cards]
    F, y = [], []
    for i, s in enumerate(slugs):
        for grey in (False, True):
            F.append(feat(render(f"data/card_assets_150/{s}.png", grey=grey)))
            y.append(i)
    F, y = np.stack(F), np.array(y)

    # leave-one-render-out nearest neighbour: can a perfect classifier separate these at tile size?
    correct = 0
    for k in range(len(F)):
        d = ((F - F[k]) ** 2).sum(1)
        d[k] = 9e9
        correct += int(y[d.argmin()] == y[k])
    print(f"nearest-neighbour on tile-sized renders: {correct}/{len(F)} = {100 * correct / len(F):.0f}%")

    # pairwise similarity: which cards are structurally the same picture at this size?
    sim = F @ F.T
    pairs = []
    for i, j in itertools.combinations(range(len(cards)), 2):
        lit_i, grey_i = 2 * i, 2 * i + 1
        lit_j, grey_j = 2 * j, 2 * j + 1
        worst = max(sim[lit_i, lit_j], sim[grey_i, grey_j], sim[lit_i, grey_j])
        pairs.append((worst, cards[i], cards[j]))
    pairs.sort(reverse=True)
    print("most confusable pairs (cosine on gradient maps, 1.00 = identical):")
    for s, a, b in pairs[:6]:
        print(f"  {s:.3f}  {a}  vs  {b}")


if __name__ == "__main__":
    main()
