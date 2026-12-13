"""Re-cut the labelled tiles from their source frames, at the CORRECTED hand geometry.

Why this exists: the first re-cut (data/recrop_A) collapsed onto 16 unique images for 128 tiles - the source mapping
was lost, so ten tiles showed the same picture. Diversity is the whole point of a seed set, so the cut is rebuilt here
from the CSV's own `source` column (clip@seconds), one frame per row, with the measured geometry:

    live 800x1340:  centres x 258/400/543/685, y 1193, half-size 67x82
    recorded 420x704: the same box scaled by 420/800 and 704/1340

    python tools/recrop_from_csv.py --csv data/label_seed_A.csv --out data/recrop_A2 --prefix T
"""
import argparse
import csv
import glob
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image

VIDEO_ROOT = os.path.expanduser("~/.hermes/cra/videos")
SLOTS = [(258, 1193), (400, 1193), (543, 1193), (685, 1193)]
HW, HH = 67, 82


def find_clip(name):
    hits = glob.glob(os.path.join(VIDEO_ROOT, "*", name))
    return hits[0] if hits else None


def frame_at(clip, seconds, td):
    p = os.path.join(td, f"{abs(hash((clip, seconds))) % 10**8}.png")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", str(seconds),
                    "-i", clip, "-frames:v", "1", p], capture_output=True)
    return p if os.path.exists(p) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--prefix", default="")
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.csv)))
    os.makedirs(a.out, exist_ok=True)
    made = missing = 0
    cache = {}
    with tempfile.TemporaryDirectory() as td:
        for r in rows:
            src = r.get("source", "")
            if "@" not in src:
                missing += 1
                continue
            clip_name, secs = src.rsplit("@", 1)
            secs = float(secs.rstrip("s"))
            clip = find_clip(clip_name)
            if not clip:
                missing += 1
                continue
            key = (clip, secs)
            if key not in cache:
                cache[key] = frame_at(clip, secs, td)
            p = cache[key]
            if not p:
                missing += 1
                continue
            img = np.asarray(Image.open(p).convert("RGB"))
            h, w = img.shape[:2]
            sx, sy = w / 800.0, h / 1340.0
            cx, cy = SLOTS[int(r["slot"]) - 1]
            box = (int((cx - HW) * sx), int((cy - HH) * sy), int((cx + HW) * sx), int((cy + HH) * sy))
            tile = img[box[1]:box[3], box[0]:box[2]]
            if tile.size == 0:
                missing += 1
                continue
            Image.fromarray(tile).save(os.path.join(a.out, f"{r['id']}.png"))
            made += 1

    files = glob.glob(os.path.join(a.out, "*.png"))
    uniq = len({open(f, "rb").read() for f in files})
    print(f"{made} tiles written to {a.out}, {missing} missing sources")
    print(f"unique images: {uniq}/{len(files)}")


if __name__ == "__main__":
    main()
