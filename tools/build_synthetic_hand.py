"""Synthetic hand tiles for the 8 deck cards, built from the card art - labels are exact by construction.

Real labelled tiles do not exist yet, and the supervised run that used play-derived labels was rejected by the
play-mix gate. Card art gives labels for free, but art alone is not what the bot sees, so each sample is pushed through
the transformations the game applies:

  * scale and small rotation (the hand tile is 140x156 live, 68x80 in recordings)
  * brightness / contrast / gamma - and a GREYED variant, because an unaffordable card is drawn monochrome
  * blur and JPEG noise (recordings are re-encoded)
  * an optional level badge in the corner, as the game draws one
  * a real hand-background patch behind the card edges, sampled from the sheets

    python tools/build_synthetic_hand.py --per-card 600
"""
import argparse
import glob
import json
import os
import random

import cv2
import numpy as np
from PIL import Image

ASSETS = "data/card_assets_150"


def real_tiles():
    """Actual in-game tiles, used both as background plates and as colour references.

    Synthetic renders matched only their own art: the model then predicted an impossible hand on 66.5% of real frames.
    The gap is the real capture - hand plate, level badge, compression, the greyed overlay - so the generator borrows
    those statistics from real tiles instead of inventing them.
    """
    out = []
    for p in glob.glob("shots/label_sheet_T*.png") + glob.glob("shots/label_sheet_B*.png"):
        a = np.asarray(Image.open(p).convert("RGB"))
        h, w = a.shape[:2]
        for y in range(8, h - 150, 167):
            for x in range(8, w - 130, 128):
                t = a[y:y + 137, x:x + 120]
                if t.size:
                    out.append(t)
    return out


def colour_match(img, ref):
    """Shift img's per-channel mean/std to ref's - cheap style transfer, keeps the artwork."""
    out = img.astype(np.float32)
    for c in range(3):
        m, s = out[:, :, c].mean(), out[:, :, c].std() + 1e-6
        rm, rs = ref[:, :, c].mean(), ref[:, :, c].std() + 1e-6
        out[:, :, c] = (out[:, :, c] - m) * (rs / s) + rm
    return np.clip(out, 0, 255)


def add_badge(img):
    """A small white level badge, as drawn in the top-left of a real tile."""
    h, w = img.shape[:2]
    r = max(4, int(min(h, w) * 0.13))
    cv2.circle(img, (int(r * 1.2), int(r * 1.2)), r, (235, 235, 235), -1, cv2.LINE_AA)
    cv2.circle(img, (int(r * 1.2), int(r * 1.2)), r, (60, 60, 60), 1, cv2.LINE_AA)
    return img


def augment(art, bg, size=(120, 137)):
    target_w, target_h = size
    h, w = art.shape[:2]
    s = random.uniform(0.86, 1.14)
    ang = random.uniform(-3, 3)
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, s)
    art = cv2.warpAffine(art, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    art = cv2.resize(art, (target_w, target_h), interpolation=cv2.INTER_AREA)

    # background plate + subtle drop shadow, so the card is not perfectly flush with the tile edges
    canvas = cv2.resize(bg, (target_w, target_h), interpolation=cv2.INTER_NEAREST).astype(np.float32)
    pad = random.randint(0, 3)
    canvas[pad:target_h - pad, pad:target_w - pad] = art[pad:target_h - pad, pad:target_w - pad]

    img = canvas.astype(np.float32)
    img = img * random.uniform(0.82, 1.18) + random.uniform(-12, 12)
    g = random.uniform(0.85, 1.15)
    img = np.clip(img, 0, 255) ** g

    if random.random() < 0.45:                       # unaffordable: desaturated, dimmed
        grey = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
        img = np.stack([grey] * 3, -1).astype(np.float32) * random.uniform(0.75, 1.0)

    img = np.clip(img, 0, 255).astype(np.uint8)
    if random.random() < 0.8:
        img = add_badge(img.copy())
    if random.random() < 0.7:
        img = cv2.GaussianBlur(img, (3, 3), random.uniform(0.3, 0.9))
    if random.random() < 0.5:
        img = np.clip(img.astype(np.float32) + np.random.normal(0, random.uniform(2, 7), img.shape), 0, 255).astype(np.uint8)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-card", type=int, default=600)
    ap.add_argument("--out", default="data/synth_hand")
    ap.add_argument("--deck", default="spear-giant")
    a = ap.parse_args()

    cards = json.load(open("data/decks.json"))["decks"][a.deck]["cards"]
    refs = real_tiles()
    if not refs:
        raise SystemExit("no real tiles found in shots/ - run make_label_sheet.py first")
    bgs = [r[:40, :40] for r in refs[:50]]
    os.makedirs(a.out, exist_ok=True)
    manifest = []
    for name in cards:
        slug = name.lower().replace(" ", "-").replace(".", "").replace("é", "e")
        src = os.path.join(ASSETS, f"{slug}.png")
        if not os.path.exists(src):
            print("missing asset", src)
            continue
        art = np.asarray(Image.open(src).convert("RGB"))
        d = os.path.join(a.out, slug)
        os.makedirs(d, exist_ok=True)
        for i in range(a.per_card):
            img = augment(art, random.choice(bgs))
            img = colour_match(img, random.choice(refs)).astype(np.uint8)
            p = os.path.join(d, f"{i:04d}.jpg")
            Image.fromarray(img).save(p, quality=92)
            manifest.append((p, slug))
    print(f"{len(manifest)} synthetic tiles -> {a.out}")
    with open(os.path.join(a.out, "manifest.tsv"), "w") as f:
        for p, s in manifest:
            f.write(f"{p}\t{s}\n")


if __name__ == "__main__":
    main()
