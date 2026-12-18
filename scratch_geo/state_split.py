"""Split per-tile match quality by lit vs unaffordable, at the corrected crop."""
import glob

import cv2
import numpy as np
from PIL import Image

SL = ["goblins", "archers", "minions", "spear-goblins", "fireball", "giant", "mini-pekka", "musketeer"]
A = {s: cv2.cvtColor(np.asarray(Image.open(f"data/card_assets_150/{s}.png").convert("RGB")),
                     cv2.COLOR_RGB2GRAY) for s in SL}


def ncc(a, b):
    a = a.astype(np.float32); b = b.astype(np.float32)
    a -= a.mean(); b -= b.mean()
    return float((a * b).sum() / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-6))


def warp_to(a, W, H, x0=9, y0=10, x1=139, y1=169):
    sx, sy = W / (x1 - x0), H / (y1 - y0)
    M = np.array([[sx, 0, -x0 * sx], [0, sy, -y0 * sy]], np.float32)
    return cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_AREA)


T = {s: warp_to(A[s], 70, 86) for s in SL}
rows = []
for f in sorted(glob.glob("scratch_geo/fr_*_web.mp4_*.png")):
    a = np.asarray(Image.open(f).convert("RGB"))
    if a.shape[:2] != (704, 420):
        continue
    for i in range(4):
        t = a[583:669, 100 + i * 70:170 + i * 70]
        tg = cv2.cvtColor(t, cv2.COLOR_RGB2GRAY)
        sat = float(cv2.cvtColor(t, cv2.COLOR_RGB2HSV)[:, :, 1].mean())
        sc = sorted(((ncc(T[s], tg), s) for s in SL), reverse=True)
        rows.append((sat, sc[0][0], sc[0][0] - sc[1][0]))

a = np.array(rows)
for name, m in (("LIT", a[:, 0] >= 45), ("GREY", a[:, 0] < 45)):
    s = a[m]
    print(f"{name} n={len(s)} best mean {s[:,1].mean():.3f} p10 {np.percentile(s[:,1],10):.3f} | "
          f"margin mean {s[:,2].mean():.3f} med {np.median(s[:,2]):.3f} frac<0.05 {(s[:,2]<0.05).mean():.2f}")
