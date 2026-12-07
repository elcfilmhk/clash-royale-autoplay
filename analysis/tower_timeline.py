"""Tower HP timeline per match from the dumped frames + alignment to match clock."""
import csv
import glob
import os
import statistics
import sys

import numpy as np
from PIL import Image

OUT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(OUT)
ARENA = (260, 1075)


def bar(img, x0, y0, y1, colour):
    a = img.astype(np.int32)
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    if colour == "r":
        m = (R > 130) & (R - G > 60) & (R - B > 55)
    else:
        m = (B > 120) & (B - R > 55) & (B - G > 20)
    best = 0
    for y in range(y0, y1):
        row = m[y, x0 - 6:x0 + 96]
        idx = np.where(row)[0]
        if not len(idx) or idx[0] > 10:
            continue
        end = idx[0]
        for i in idx[1:]:
            if i - end > 3:
                break
            end = i
        best = max(best, end - idx[0] + 1)
    return best


def elixir(img):
    a = img.astype(np.int32)
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    pink = (R > 160) & (B > 120) & (G < 150) & (R - G > 55) & (B - G > 20)
    best = (0, None)
    for y in range(1290, 1340):
        cols = np.where(pink[y])[0]
        if len(cols) > 60 and len(cols) > best[0]:
            best = (len(cols), (float(np.percentile(cols, 99.0)) - 85) / 666 * 10)
    if best[1] is None:
        return None
    return round(max(0.0, min(10.0, best[1])), 2)


def series(tag):
    files = sorted(glob.glob(os.path.join(BASE, "runs/frames", tag, "*.jpg")))
    rows = []
    for i, p in enumerate(files):
        img = np.array(Image.open(p).convert("RGB"))
        rows.append({
            "i": i,
            "ourL": bar(img, 174, 826, 850, "b"), "ourR": bar(img, 569, 826, 850, "b"),
            "theirL": bar(img, 174, 190, 206, "r"), "theirR": bar(img, 569, 190, 206, "r"),
            "elix": elixir(img)})
    return rows


def smooth(rows, key, k=3):
    out = []
    for i, r in enumerate(rows):
        w = [x[key] for x in rows[max(0, i - k):i + k + 1]]
        out.append(sorted(w)[len(w) // 2])
    return out


def main():
    tags = sys.argv[1:] or ["080015", "080406", "080728", "081235", "081558"]
    summary = []
    for tag in tags:
        rows = series(tag)
        n = len(rows)
        out = []
        for key in ("ourL", "ourR", "theirL", "theirR"):
            out.append((key, smooth(rows, key)))
        with open(os.path.join(OUT, f"tower-ts-{tag}.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["i", "ourL", "ourR", "theirL", "theirR", "elixir"])
            for i, r in enumerate(rows):
                w.writerow([i] + [s[i] for _, s in out] + [r["elix"]])
        # first sustained zero (>=4 consecutive frames)
        def first_dead(s):
            for i in range(len(s) - 4):
                if s[i] == 0 and all(v == 0 for v in s[i:i + 5]):
                    return i
            return None
        info = {k: first_dead(s) for k, s in out}
        summary.append((tag, n, info))
        print(f"{tag}: frames={n}  first sustained 0 -> "
              + "  ".join(f"{k}={v}" for k, v in info.items()))
        print("   ourL:", " ".join(str(v) for v in out[0][1][::5]))
        print("   ourR:", " ".join(str(v) for v in out[1][1][::5]))
        print("   thL :", " ".join(str(v) for v in out[2][1][::5]))
        print("   thR :", " ".join(str(v) for v in out[3][1][::5]))


if __name__ == "__main__":
    main()
