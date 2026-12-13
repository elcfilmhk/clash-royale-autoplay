"""Same-card vs different-card separability on REAL 800x1340 live tiles, no labels.

Three facts are exact without labels:
  * different slots in one frame = four different cards (the deck holds one copy of each),
  * the same slot in two consecutive frames with no elixir drop = the same physical card,
    with only nuisance change (jpeg, +/- a pixel of scale, level animation).
So AUC(same, different) is a valid, take-free measure of whether a descriptor can carry identity
on the deployment domain. A descriptor whose AUC sits at 0.95 leaves ~5% per-card error floor;
0.99+ is compatible with 100% after the queue constraint.

Feature sets compared: raw 32x32 grey, per-tile standardised grey, edge magnitude (NCC), edge+colour.
"""
import glob, json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, ".")
import cv2

SLOTS = [256, 396, 540, 676]
Y, W, H = 1190, 68, 78
FR = "/tmp/cra-daily/runs/frames"

def tile(img, cx):
    return img[Y - H // 2:Y + H // 2, cx - W // 2:cx + W // 2]

def f_raw(t):
    g = cv2.cvtColor(t, cv2.COLOR_RGB2GRAY)
    g = cv2.resize(g, (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.
    return g.ravel() / (np.linalg.norm(g.ravel()) + 1e-6)

def f_std(t):
    g = cv2.cvtColor(t, cv2.COLOR_RGB2GRAY)
    g = cv2.resize(g, (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32)
    g = (g - g.mean()) / (g.std() + 1e-6)
    return g.ravel() / (np.linalg.norm(g.ravel()) + 1e-6)

def f_edge(t):
    g = cv2.cvtColor(t, cv2.COLOR_RGB2GRAY)
    g = cv2.resize(g, (64, 64), interpolation=cv2.INTER_AREA)
    g = cv2.GaussianBlur(g, (3, 3), 0)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    m = cv2.magnitude(gx, gy); m = (m - m.mean()) / (m.std() + 1e-6)
    return m.ravel() / (np.linalg.norm(m.ravel()) + 1e-6)

def f_edge_col(t):
    e = f_edge(t); hsv = cv2.cvtColor(t, cv2.COLOR_RGB2HSV).astype(np.float32)
    hh = cv2.calcHist([hsv.astype(np.uint8)], [0, 1], None, [12, 8], [0, 180, 0, 256]).ravel()
    hh = hh / (hh.sum() + 1e-6)
    return np.concatenate([e * 0.7, hh * 1.0])

F = {"raw": f_raw, "std": f_std, "edge": f_edge, "edge+col": f_edge_col}

frames = []
for d in sorted(glob.glob(os.path.join(FR, "*"))):
    for p in sorted(glob.glob(os.path.join(d, "*.jpg"))):
        frames.append(p)
print(len(frames), "frames")

# elixir per frame via the pink bar, same rule the bot uses (bar y~1298? use senses)
from autoplay.senses import Senses
S = Senses()
recs = []
for p in frames:
    img = np.asarray(Image.open(p).convert("RGB"))
    if img.shape[:2] != (1340, 800):
        continue
    el = S.read(img).get("elixir")
    recs.append((p, el, [tile(img, cx) for cx in SLOTS]))
print(len(recs), "usable frames")

# consecutive pairs inside a clip: index order == time order
pairs = []
for i in range(1, len(recs)):
    if os.path.dirname(recs[i][0]) != os.path.dirname(recs[i - 1][0]):
        continue
    el0, el1 = recs[i - 1][1], recs[i][1]
    if el0 is None or el1 is None:
        continue
    pairs.append((i - 1, i, el1 - el0))
print("pairs", len(pairs), "flat", sum(1 for _, _, d in pairs if abs(d) < 0.2))

def auc(pos, neg):
    pos, neg = np.asarray(pos), np.asarray(neg)
    allv = np.concatenate([pos, neg]); order = allv.argsort()
    ranks = np.empty(len(allv)); ranks[order] = np.arange(1, len(allv) + 1)
    # ties: average rank
    import scipy.stats as st
    ranks = st.rankdata(allv)
    return (ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))

for name, fn in F.items():
    cache = {}
    def get(i, s):
        k = (i, s)
        if k not in cache: cache[k] = fn(recs[i][2][s])
        return cache[k]
    pos, neg, neg_far = [], [], []
    for a, b, d in pairs:
        if abs(d) < 0.2:                     # no play: all four slots are the same physical card
            for s in range(4):
                pos.append(float(get(a, s) @ get(b, s)))
            for s in range(4):
                for t in range(s + 1, 4):
                    neg.append(float(get(a, s) @ get(a, t)))   # same frame, different slots = different cards
    print(f"{name:9s} pos n={len(pos)} mean {np.mean(pos):.3f}  neg n={len(neg)} mean {np.mean(neg):.3f}  "
          f"AUC {auc(pos, neg):.4f}  gap {np.mean(pos)-np.mean(neg):.3f}")
