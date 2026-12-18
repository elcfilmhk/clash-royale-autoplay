"""Badge reader v2: local-contrast threshold, so a greyed (unaffordable) card reads the same as a lit one.

The reviewed badge model failed for one identified reason: `digit_feat` thresholded the digit at a fraction of the
GLOBAL 97th percentile of the badge crop. On a greyed card the whole tile - glyph included - is dimmed, so that
threshold lands in the background and the glyph collapses onto the cost-2 centroid. That produced the 59.6% necessary-
condition hit rate (below the 73% chance rate) and the 65.6% cost-multiset instability on static hands.

v2 normalises INSIDE the badge: Otsu on the badge crop, then a glyph mask that is contrast-stretched to a fixed
dynamic range before being resized to 20x20. Affordability then cancels out, because it is a monotone dimming.

Reported metrics are the ones the review established, so this is directly comparable:
  * static-hand stability: cost multiset should NOT change between frames with no play (old: 34.4%)
  * deck-proportion check: costs must appear ~2:2:3:3:4:4:4:5 across a large sample

    python tools/badge_v2.py --clips 12
"""
import argparse
import glob
import os
import subprocess
import tempfile
from collections import Counter

import cv2
import numpy as np
from PIL import Image

SLOTS = [(256, 1190), (396, 1190), (540, 1190), (676, 1190)]
BADGE = (-20, 46, 20, 78)
EXPECT = {2: 2, 3: 2, 4: 3, 5: 1}


def badge_glyph(img):
    """Otsu inside the badge, glyph contrast-stretched. Same input, same output, regardless of affordability."""
    a = np.asarray(img.convert("L")).astype(np.uint8)
    if a.size == 0:
        return None
    _, mask = cv2.threshold(a, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # the glyph is the MINORITY class inside the badge (a single digit on a coloured drop)
    if mask.mean() > 127:
        mask = 255 - mask
    if (mask > 0).sum() < 4:
        return None
    ys, xs = np.where(mask > 0)
    g = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    g = cv2.resize(g, (20, 20), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    return g.ravel()


def read_frames(clip, fps=1.0):
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "default=nw=1:nk=1", clip], capture_output=True, text=True).stdout or 180)
    out = []
    with tempfile.TemporaryDirectory() as td:
        n = max(2, int(dur * fps))
        for i in range(n):
            p = os.path.join(td, f"{i:04d}.png")
            subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{(i + 0.5) * dur / n:.2f}",
                            "-i", clip, "-frames:v", "1", p], capture_output=True)
            if os.path.exists(p):
                out.append(np.asarray(Image.open(p).convert("RGB")))
    return out


def old_feat(img):
    a = np.asarray(img.convert("RGB")).astype(np.int16)
    lum = a.max(axis=2)
    thr = max(90, 0.72 * float(np.percentile(lum, 97)))
    white = lum > thr
    if white.sum() < 6:
        return None
    ys, xs = np.where(white)
    c = Image.fromarray((white[ys.min():ys.max() + 1, xs.min():xs.max() + 1] * 255).astype(np.uint8))
    return (np.asarray(c.resize((20, 20), Image.LANCZOS), dtype=np.float32) / 255.0).ravel()


def live_stability(frames_root, limit=400):
    """Apples-to-apples with the review: LIVE 800x1340 frames, pairs whose elixir did not move (no play)."""
    import glob as _g
    import sys
    sys.path.insert(0, ".")
    from autoplay.senses import Senses
    z = np.load("data/badge_costs.npz")
    senses = Senses()
    files = sorted(_g.glob(os.path.join(frames_root, "**", "*.jpg"), recursive=True))[:limit]
    res = {"old": [0, 0], "v2": [0, 0]}
    prev = None
    glyphs2 = []
    for f in files:
        img = np.asarray(Image.open(f).convert("RGB"))
        if img.shape[:2] != (1340, 800):
            continue
        st = senses.read(img)
        if st.get("elixir") is None:
            continue
        row = {"old": [], "v2": []}
        for cx, cy in SLOTS:
            crop = Image.fromarray(img[cy + BADGE[1]:cy + BADGE[3], cx + BADGE[0]:cx + BADGE[2]])
            o = old_feat(crop)
            row["old"].append(None if o is None else
                              int(z["cost_by_cluster"][int(np.argmin(((z["centers"] - o) ** 2).sum(axis=1)))]))
            g = badge_glyph(crop)
            row["v2"].append(None if g is None else g)
            if g is not None:
                glyphs2.append(g)
        # v2 glyphs are arrays, so they are compared in the second pass (after k-means is fitted); only the old
        # integer-cost path belongs here. `None not in a` on an array raises "truth value is ambiguous".
        if prev is not None and abs(st["elixir"] - prev[0]) < 0.15:
            a, b = row["old"], prev[1]["old"]
            if None not in a and None not in b:
                res["old"][1] += 1
                res["old"][0] += a != b
        prev = (st["elixir"], row)
    # v2 needs a kmeans fit before it can be compared
    if glyphs2:
        from sklearn.cluster import KMeans
        km = KMeans(n_clusters=4, n_init=10, random_state=0).fit(np.stack(glyphs2))
        # re-walk with the fitted model
        res["v2"] = [0, 0]
        prev = None
        for f in files:
            img = np.asarray(Image.open(f).convert("RGB"))
            if img.shape[:2] != (1340, 800):
                continue
            st = senses.read(img)
            if st.get("elixir") is None:
                continue
            cur = []
            for cx, cy in SLOTS:
                g = badge_glyph(Image.fromarray(img[cy + BADGE[1]:cy + BADGE[3], cx + BADGE[0]:cx + BADGE[2]]))
                cur.append(None if g is None else int(km.predict(g.reshape(1, -1))[0]))
            if prev is not None and abs(st["elixir"] - prev[0]) < 0.15 and None not in cur and None not in prev[1]:
                res["v2"][1] += 1
                res["v2"][0] += cur != prev[1]
            prev = (st["elixir"], cur)
    for k in ("old", "v2"):
        c, n = res[k]
        print(f"{k:4s}: cost vector changed on {c}/{n} flat-elixir pairs = {100 * c / max(n, 1):.1f}%")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", default=os.path.expanduser("~/.hermes/cra/videos"))
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--fps", type=float, default=1.0)
    ap.add_argument("--live", default="", help="dump dir of 800x1340 frames for the apples-to-apples stability test")
    a = ap.parse_args()

    if a.live:
        live_stability(a.live)
        return
    files = sorted(glob.glob(os.path.join(a.clips, "**", "*_web.mp4"), recursive=True))[-a.n:]
    glyphs, per_epoch = [], []
    for clip in files:
        frames = read_frames(clip, a.fps)
        seq = []
        for f in frames:
            # SLOTS/BADGE are in 800x1340 live coordinates; the recordings are 420x704. Scale, or every crop lands
            # outside the hand and the run finds zero glyphs (measured: "need at least one array to stack").
            sx = f.shape[1] / 800.0
            sy = f.shape[0] / 1340.0
            row = []
            for cx, cy in SLOTS:
                cx, cy = cx * sx, cy * sy
                x0, y0, x1, y1 = int(cx + BADGE[0] * sx), int(cy + BADGE[1] * sy), int(cx + BADGE[2] * sx), int(cy + BADGE[3] * sy)
                g = badge_glyph(Image.fromarray(f[y0:y1, x0:x1]))
                row.append(g)
                if g is not None:
                    glyphs.append(g)
            seq.append(row)
        per_epoch.append(seq)

    X = np.stack(glyphs)
    from sklearn.cluster import KMeans
    km = KMeans(n_clusters=4, n_init=10, random_state=0).fit(X)
    sizes = np.bincount(km.labels_, minlength=4)
    print(f"{len(X)} badge glyphs -> cluster sizes {sizes.tolist()}")
    print(f"deck expectation (2:2:3:3:4:4:4:5) proportions: "
          f"{[round(v / 8, 3) for v in (3, 2, 3, 1)]}  observed: {[round(s / sizes.sum(), 3) for s in sorted(sizes, reverse=True)]}")

    # static-hand stability on video: consecutive frames at 1 fps almost always have no play
    stable = changed = 0
    labels = {}
    idx = 0
    for seq in per_epoch:
        prev = None
        for row in seq:
            cur = []
            for g in row:
                if g is None:
                    cur.append(-1)
                    continue
                j = int(km.predict(g.reshape(1, -1))[0])
                cur.append(j)
                idx += 1
            if prev is not None and -1 not in cur and -1 not in prev:
                changed += sum(1 for x, y in zip(cur, prev) if x != y) > 0
                stable += 1
            prev = cur
    print(f"static-hand stability: cost vector changed between frames in {changed}/{stable} = "
          f"{100 * changed / max(stable, 1):.1f}% (old model: 65.6%)")


if __name__ == "__main__":
    main()
