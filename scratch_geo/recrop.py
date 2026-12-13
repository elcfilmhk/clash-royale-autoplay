"""Re-cut the labelled tile corpus with the measured card rectangle.

Why: tools/make_label_sheet.py crops 68x60 (video) / 140x96 (live) and pastes at 120x137, which
loses the bottom 30-41% of every card and stretches what remains by 1.29x. The measured card boxes
are 70x86 at 420x704 and 133x163 at 800x1340 (docs/TEAM-GEOMETRY.md). The label CSVs carry
(source frame, slot), so every tile can be re-cut without re-labelling.

    python scratch_geo/recrop.py --csv data/label_seed_A.csv --out data/recrop_A
    python scratch_geo/recrop.py --csv data/label_seed_A.csv --out data/recrop_A --sheet shots/recrop_A.png
"""
import argparse
import csv
import glob
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw

# Measured, not assumed (docs/TEAM-GEOMETRY.md §1). The old constants had 72 and 140 pitch, which
# mis-centres slot 3/4 by 5 px (video) and 8.5 px (live) - 6-16% of the card width.
SLOTS_VID = [135, 210, 285, 360]                 # left edges 101/176/251/326, width 68
SLOTS_LIVE = [258, 400, 542, 684]                # left edges 192/334/477/619, width 133, pitch 142.25
VID_BOX = (34, 43)                               # half width, half height at 420x704 -> 68x86
LIVE_BOX = (66, 81)                              # -> 133 x 163
TILE_W, TILE_H = 133, 163                        # native live size; the video tile is upscaled
PER_PAGE, COLS, PAD, STEP = 40, 8, 10, 175


def find_video(name):
    hits = glob.glob(os.path.expanduser(f"~/.hermes/cra/videos/*/{name}"))
    return sorted(hits)[-1] if hits else None


def frame_at(video, tsec, cache):
    if tsec in cache:
        return cache[tsec]
    if not os.path.exists(video):
        return None
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "f.png")
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", str(tsec),
                        "-i", video, "-frames:v", "1", p], capture_output=True)
        img = np.asarray(Image.open(p).convert("RGB")) if os.path.exists(p) else None
    cache[tsec] = img
    return img


def cut(img, slot):
    h, w = img.shape[:2]
    hw, hh = (LIVE_BOX if (w, h) == (800, 1340) else VID_BOX)
    cx = (SLOTS_LIVE if (w, h) == (800, 1340) else SLOTS_VID)[slot]
    cy = 1194 if (w, h) == (800, 1340) else 626
    t = img[cy - hh:cy + hh, cx - hw:cx + hw]
    if t.size == 0:
        return None
    return np.asarray(Image.fromarray(t).resize((TILE_W, TILE_H), Image.LANCZOS))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="data/label_seed_A.csv")
    ap.add_argument("--out", default="data/recrop_A")
    ap.add_argument("--sheet", default=None)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    rows = list(csv.DictReader(open(a.csv)))
    cache, got, missed, skipped = {}, [], [], 0
    tiles = []
    for r in rows:
        src, slot = r["source"], int(r["slot"]) - 1
        name, _, tsec = src.partition("@")
        vid = find_video(name)
        if vid is None:
            skipped += 1
            continue
        img = frame_at(vid, tsec.rstrip("s"), cache)
        if img is None:
            missed.append(r["id"])
            continue
        t = cut(img, slot)
        if t is None:
            missed.append(r["id"])
            continue
        p = os.path.join(a.out, r["id"] + ".png")
        Image.fromarray(t).save(p)
        got.append((r["id"], t))
    print(f"{a.csv}: {len(got)} re-cut, {len(missed)} no frame, {skipped} video not found")

    if a.sheet and got:
        rowsn = (len(got) + COLS - 1) // COLS
        sheet = Image.new("RGB", (2 * PAD + COLS * (TILE_W // 2 + 8), PAD + rowsn * STEP), (14, 14, 14))
        d = ImageDraw.Draw(sheet)
        for k, (tid, t) in enumerate(got):
            r, c = divmod(k, COLS)
            x, y = PAD + c * (TILE_W // 2 + 8), PAD + r * STEP
            sheet.paste(Image.fromarray(t).resize((TILE_W // 2, TILE_H // 2)), (x, y))
            d.text((x, y + TILE_H // 2 + 2), tid, fill=(200, 200, 200))
        sheet.save(a.sheet)
        print("sheet", a.sheet)


if __name__ == "__main__":
    main()
