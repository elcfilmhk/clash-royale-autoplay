"""Build hand-card templates from LIVE frames the bot itself captured (CRA_DUMP=1).

Why live frames and not video: the recorded *_web.mp4 clips are 420x704 and their horizontal framing does not
line up with the 800x1340 screencap the decoder reads. Harvesting from video needed a coordinate guess, and the
guess was wrong by 10-35 px - crops cut across card borders, which is why every earlier clustering attempt looked
"mixed" (see tools/harvest_hands.py, patched 2026-12-12).

The runner's CRA_DUMP=1 writes exactly the frames the bot sees, at native resolution. Slot geometry there is
VERIFIED: cropping x 256/400/542/683, y 1190, +-70x78 yields four complete card faces.

Pipeline (same shape as tools/build_hand_templates.py, new source):
  1. crop the four slots from every dump frame
  2. k-means into K clusters on downscaled colour+grey features
  3. render a contact sheet for the ONE labelling pass
  4. GATE, label-free: a deck holds one copy of each card, so a frame whose four slots collapse onto fewer than
     four clusters is a provable misread. `distinct_rate` is that fraction. Nothing here claims identity accuracy.

    python tools/hand_templates_live.py --frames DIR --k 8 --sheet shots/live_sheet.png
"""
import argparse
import glob
import json
import os

import numpy as np
from PIL import Image, ImageDraw
from sklearn.cluster import KMeans

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLOT_X = (256, 400, 542, 683)     # measured card centres on the 800x1340 frame (edges 192 / 320-335 / 464-478 / 606-620 / 746)
CY, HW, HH = 1190, 70, 78


def feat(im):
    g = np.asarray(im.convert("L").resize((20, 24)), dtype=np.float32) / 255.0
    c = np.asarray(im.resize((10, 12))).astype(np.float32) / 255.0
    return np.concatenate([g.ravel(), c.ravel()])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", required=True, help="dir of dump frames (jpg/png)")
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--sheet", default=os.path.join(ROOT, "shots", "live_sheet.png"))
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "hand_live_clusters.npz"))
    ap.add_argument("--max", type=int, default=4000)
    a = ap.parse_args()

    files = sorted(glob.glob(os.path.join(a.frames, "*.jpg")) + glob.glob(os.path.join(a.frames, "*.png"))
                   + glob.glob(os.path.join(a.frames, "**", "*.jpg"), recursive=True)
                   + glob.glob(os.path.join(a.frames, "**", "*.png"), recursive=True))
    files = sorted(set(files))
    if not files:
        raise SystemExit(f"no frames in {a.frames}")
    files = files[:: max(1, len(files) // a.max)][: a.max]
    print(f"{len(files)} frames")

    crops, origin = [], []
    for f in files:
        try:
            im = Image.open(f).convert("RGB")
        except Exception:
            continue
        if im.size != (800, 1340):
            continue
        for i, cx in enumerate(SLOT_X):
            crops.append(im.crop((cx - HW, CY - HH, cx + HW, CY + HH)))
            # Full path, not basename: the dump numbers frames per MATCH (00000.jpg in every match dir), so a
            # basename key collapses ~3600 frames onto 15 groups and reports a meaningless distinct_rate.
            origin.append((f, i))
    if not crops:
        raise SystemExit("frames were not 800x1340 - is CRA_DUMP writing something else?")

    X = np.stack([feat(c) for c in crops])
    km = KMeans(n_clusters=a.k, n_init=10, random_state=0).fit(X)
    lab = km.labels_
    print(f"{len(crops)} crops -> {a.k} clusters, sizes {np.bincount(lab, minlength=a.k).tolist()}")

    # label-free gate: four slots of one frame must land on four different clusters
    per_frame = {}
    for (name, slot), c in zip(origin, lab):
        per_frame.setdefault(name, []).append(int(c))
    full = [v for v in per_frame.values() if len(v) == 4]
    distinct = sum(1 for v in full if len(set(v)) == 4)
    print(f"distinct_rate: {distinct}/{len(full)} = {distinct / max(len(full), 1):.1%} frames with 4 distinct cards")

    cw, ch = 120, 156
    sheet = Image.new("RGB", (70 + a.samples * cw, a.k * (ch + 8)), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    for c in range(a.k):
        idx = np.where(lab == c)[0]
        pick = idx[np.linspace(0, len(idx) - 1, min(a.samples, len(idx))).astype(int)]
        y = c * (ch + 8)
        d.text((6, y + ch // 2), f"C{c}", fill=(255, 255, 0))
        for j, i in enumerate(pick):
            sheet.paste(crops[i].convert("RGB").resize((cw - 2, ch)), (70 + j * cw, y))
        print(f"C{c} n={len(idx)}")
    os.makedirs(os.path.dirname(a.sheet), exist_ok=True)
    sheet.save(a.sheet)
    np.savez_compressed(a.out, labels=lab, centers=km.cluster_centers_,
                        origin=np.array([f"{n}:{s}" for n, s in origin]))
    print("sheet ->", a.sheet)
    print("clusters ->", a.out)


if __name__ == "__main__":
    main()
