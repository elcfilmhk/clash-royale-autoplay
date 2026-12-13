"""Follow-up: where do the 5% ambiguous pairs live, and does settling remove them?"""
import glob, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, ".")
import cv2
from autoplay.senses import Senses

SLOTS = [256, 396, 540, 676]; Y, W, H = 1190, 68, 78
FR = "/tmp/cra-daily/runs/frames"

def tile(img, cx): return img[Y - H//2:Y + H//2, cx - W//2:cx + W//2]

def f_edge(t):
    g = cv2.cvtColor(t, cv2.COLOR_RGB2GRAY)
    g = cv2.resize(g, (64, 64), interpolation=cv2.INTER_AREA); g = cv2.GaussianBlur(g, (3, 3), 0)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    m = cv2.magnitude(gx, gy); m = (m - m.mean()) / (m.std() + 1e-6)
    return m.ravel() / (np.linalg.norm(m.ravel()) + 1e-6)

def sat(t):
    return float(cv2.cvtColor(t, cv2.COLOR_RGB2HSV)[:, :, 1].mean())

S = Senses(); recs = []
for d in sorted(glob.glob(os.path.join(FR, "*"))):
    for p in sorted(glob.glob(os.path.join(d, "*.jpg"))):
        img = np.asarray(Image.open(p).convert("RGB"))
        if img.shape[:2] != (1340, 800): continue
        el = S.read(img).get("elixir")
        tiles = [tile(img, cx) for cx in SLOTS]
        recs.append((d, p, el, tiles, [f_edge(t) for t in tiles], [sat(t) for t in tiles]))
print(len(recs), "frames")

def auc(pos, neg):
    import scipy.stats as st
    allv = np.concatenate([pos, neg]); r = st.rankdata(allv)
    return (r[:len(pos)].sum() - len(pos)*(len(pos)+1)/2)/(len(pos)*len(neg))

def run(label, max_d, min_sat=None, by_slot=False):
    pos, neg, bad = [], [], []
    for i in range(1, len(recs)):
        if recs[i][0] != recs[i-1][0]: continue
        e0, e1 = recs[i-1][2], recs[i][2]
        if e0 is None or e1 is None or abs(e1-e0) > max_d: continue
        for s in range(4):
            if min_sat is not None and recs[i][5][s] < min_sat: continue
            if min_sat is not None and min_sat > 0 and recs[i][5][s] < 1: continue
            v = float(recs[i-1][4][s] @ recs[i][4][s]); pos.append(v)
            if v < 0.5: bad.append((recs[i][1], s, round(v,2), round(recs[i][5][s],0), round(recs[i-1][5][s],0)))
        for s in range(4):
            for t in range(s+1, 4):
                neg.append(float(recs[i][4][s] @ recs[i][4][t]))
    print(f"{label:34s} n_pos {len(pos):4d}  AUC {auc(pos,neg):.4f}  "
          f"pos<0.5: {100*len(bad)/max(len(pos),1):.1f}%  pos p05 {np.percentile(pos,5):.2f}")
    return bad

b = run("flat |de|<0.2", 0.2)
run("flat |de|<0.05", 0.05)
run("flat |de|<0.05, sat>=40 (lit)", 0.05, 40)
print("\nworst same-card pairs (frame, slot, sim, sat_now, sat_prev):")
for x in sorted(b, key=lambda z: z[2])[:12]: print("  ", x)
