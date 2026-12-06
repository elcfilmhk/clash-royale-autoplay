"""Build hand-native card templates from recorded battle frames, and gate them offline.

Why: the deck-screen and asset-pack artwork does not transfer to the battle hand (measured in
docs/HAND-READER.md: 1/12 valid hands with the current matcher, 0-4/12 with every alternative tried). The
hand shows a zoomed, badge-overlaid crop at ~140x160 px. Templates cropped from the hand itself are the only
thing that matched well elsewhere in this project (deck capture).

Pipeline
  1. crop the 4 hand slots out of the frames in shots/hand_eval/ (recorded matches, real hands)
  2. cluster the crops (k-means on downscaled grey) - clusters are the same card, no labels needed yet
  3. a human names each cluster ONCE (8 labels, not 48) -> data/hand_cluster_labels.json
  4. templates = mean feature per labelled cluster; matching = nearest template
  5. GATE: count frames whose four slots resolve to four DISTINCT cards (a deck holds one copy of each card,
     so duplicates are provably wrong). Refuse to ship below the threshold.

    python tools/build_hand_templates.py --sheet     # write shots/clusters.png for labelling
    python tools/build_hand_templates.py             # build + evaluate with existing labels
    python tools/build_hand_templates.py --write     # also write data/hand_tpl.npz for senses.py

Cost: zero ladder matches. Everything runs on frames already on disk.
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from sklearn.cluster import KMeans

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = os.path.join(ROOT, "shots", "hand_eval")
SLOT_X = (256, 396, 540, 676)          # card centres, measured from the recorded frames (see senses.SLOTS)
CROP = (60, 1112, 156)                # half-width, top of crop, height - card body is x+-60, y 1112-1268
LABELS = os.path.join(ROOT, "data", "hand_cluster_labels.json")
OUT = os.path.join(ROOT, "data", "hand_tpl.npz")
K = 8
DECK = ["Knight", "Archers", "Minions", "Arrows", "Fireball", "Giant", "Mini P.E.K.K.A", "Musketeer"]


def feat(im):
    """Downscaled grey crop + coarse gradient: shape first, colour handled by the template mean."""
    a = np.asarray(im.convert("L").resize((24, 24)), dtype=np.float32) / 255.0
    return a.ravel()


def hist(im, inset=0.15, bins=6):
    w, h = im.size
    box = (int(w * inset), int(h * inset), int(w * (1 - inset)), int(h * 0.80))
    a = np.asarray(im.crop(box).resize((48, 48))).astype(np.int32)
    q = (a // (256 // bins)).clip(0, bins - 1)
    idx = (q[:, :, 0] * bins + q[:, :, 1]) * bins + q[:, :, 2]
    hh = np.bincount(idx.ravel(), minlength=bins ** 3).astype(np.float32)
    return hh / hh.sum()


def load():
    crops, origin = [], []
    for f in sorted(glob.glob(os.path.join(FRAMES, "*.jpg"))):
        im = Image.open(f).convert("RGB")
        for i, cx in enumerate(SLOT_X):
            crops.append(im.crop((cx - CROP[0], CROP[1], cx + CROP[0], CROP[1] + CROP[2])))
            origin.append((os.path.basename(f), i))
    return crops, origin


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", action="store_true", help="write shots/clusters.png for labelling")
    ap.add_argument("--write", action="store_true", help="write data/hand_tpl.npz")
    ap.add_argument("--min", type=int, default=11, help="gate: frames with four distinct cards")
    a = ap.parse_args()

    crops, origin = load()
    X = np.stack([feat(c) for c in crops])
    km = KMeans(n_clusters=K, n_init=10, random_state=0).fit(X)
    print(f"{len(crops)} crops from {len(set(o[0] for o in origin))} frames -> {K} clusters "
          f"(sizes {np.bincount(km.labels_).tolist()})")

    if a.sheet:
        CW, CH = 170, 190
        sheet = Image.new("RGB", (CW * 4 + 40, CH * 2 + 10), (15, 15, 15))
        d = ImageDraw.Draw(sheet)
        for k in range(K):
            idx = np.where(km.labels_ == k)[0]
            mean = np.mean([np.asarray(crops[i], dtype=np.float32) for i in idx[:3]], axis=0).astype(np.uint8)
            col, row = k % 4, k // 4
            sheet.paste(Image.fromarray(mean).resize((CW - 10, CH - 10)), (col * CW + 30, row * CH + 8))
            d.text((col * CW + 4, row * CH + 8), f"C{k}\nn={len(idx)}", fill=(255, 255, 0))
        p = os.path.join(ROOT, "shots", "clusters.png")
        sheet.save(p)
        print(f"wrote {p} - name C0..C{K-1} and put the mapping in {LABELS}")
        print('format: {"0": "Knight", "1": "Archers", ...}')
        return 0

    if not os.path.exists(LABELS):
        print(f"no labels yet: create {LABELS} mapping cluster id -> card name "
              f"(run with --sheet first)")
        return 1
    lab = {int(k): v for k, v in json.load(open(LABELS)).items()}
    missing = [k for k in range(K) if k not in lab]
    if missing:
        print(f"labels missing for clusters {missing}")
        return 1
    unknown = [v for v in lab.values() if v not in DECK]
    if unknown:
        print(f"labels not in the deck: {unknown}")
        return 1

    names = [lab[k] for k in range(K)]
    # templates: mean feature + mean colour histogram per labelled cluster
    tpl_f = np.stack([np.mean([X[i] for i in np.where(km.labels_ == k)[0]], axis=0) for k in range(K)])
    tpl_h = np.stack([np.mean([hist(crops[i]) for i in np.where(km.labels_ == k)[0]], axis=0)
                      for k in range(K)])

    def read(img):
        out = []
        for cx in SLOT_X:
            c = img.crop((cx - CROP[0], CROP[1], cx + CROP[0], CROP[1] + CROP[2]))
            f, h = feat(c), hist(c)
            d = [float(((f - tf) ** 2).sum()) + 40.0 * float(((h - th) ** 2 / (h + th + 1e-6)).sum())
                 for tf, th in zip(tpl_f, tpl_h)]
            out.append(names[int(np.argmin(d))])
        return out

    files = sorted(glob.glob(os.path.join(FRAMES, "*.jpg")))
    ok, rows = 0, []
    for f in files:
        r = read(Image.open(f).convert("RGB"))
        rows.append(r)
        ok += len(set(r)) == 4
    print(f"\nGATE: {ok}/{len(files)} frames give four distinct cards (need >= {a.min})")
    for f, r in zip(files, rows):
        print(f"  {'OK ' if len(set(r)) == 4 else 'DUP'} {os.path.basename(f):<18} {r}")
    if ok < a.min:
        print("\nFAILED the gate - do not wire this in; keep the cost-only cycle policy.")
        return 2
    if a.write:
        np.savez(OUT, feat=tpl_f, hist=tpl_h, names=np.array(names))
        print(f"\nwrote {OUT} ({len(names)} templates) - senses.py can use it")
    return 0


if __name__ == "__main__":
    sys.exit(main())
