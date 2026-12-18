"""Harvest LIT tiles only - the greyed (unaffordable) copies are what keeps breaking the grouping.

An unaffordable card is drawn desaturated, and that single change moves it further from its own lit twin than two
different lit cards are from each other. Every grouping attempt has therefore either split each card in two or merged
two cards. Rather than keep fighting it, the seed set drops the greyed copies entirely:

  * a lit tile identifies the card cleanly (within-cost 1-NN on lit art was 100% except Archers/Minions)
  * the greyed appearance can be SYNTHESISED from a lit tile by desaturation, which is exactly what the game does, so
    nothing is lost for training
  * at play time the reader can still name a greyed card by matching it against desaturated prototypes

EMPTY backplates are excluded too (interior edge energy < 20).

    python tools/harvest_lit.py --clips 160 --per-clip 4
"""
import argparse
import glob
import hashlib
import os
import subprocess
import tempfile

import cv2
import numpy as np
from PIL import Image

VIDEO_ROOT = os.path.expanduser("~/.hermes/cra/videos")
SLOTS = [(258, 1193), (400, 1193), (543, 1193), (685, 1193)]
HW, HH = 67, 82
LIT_SAT = 60.0          # measured: lit tiles ~62+ mean saturation, greyed ones ~20-35


def interior_stats(tile):
    a = np.asarray(tile.convert("RGB"))
    h, w = a.shape[:2]
    inner = a[int(h * 0.10):int(h * 0.80), int(w * 0.12):int(w * 0.88)]
    g = cv2.cvtColor(inner, cv2.COLOR_RGB2GRAY)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    edge = float(np.mean(np.hypot(gx, gy)))
    sat = float(cv2.cvtColor(inner, cv2.COLOR_RGB2HSV)[:, :, 1].mean())
    return edge, sat


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", type=int, default=160)
    ap.add_argument("--per-clip", type=int, default=4)
    ap.add_argument("--out", default="data/lit_tiles")
    ap.add_argument("--date", default="*", help="restrict to one recording day - cards differ between decks over time")
    a = ap.parse_args()

    clips = sorted(glob.glob(os.path.join(VIDEO_ROOT, a.date, "*_web.mp4")))
    if len(clips) > a.clips:
        step = len(clips) / float(a.clips)
        clips = [clips[int(i * step)] for i in range(a.clips)]
    os.makedirs(a.out, exist_ok=True)

    seen, kept, scanned = set(), 0, 0
    with tempfile.TemporaryDirectory() as td:
        for clip in clips:
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                        "-of", "default=nw=1:nk=1", clip], capture_output=True, text=True).stdout or 120)
            for k in range(a.per_clip):
                t = dur * (k + 0.5) / a.per_clip
                p = os.path.join(td, "f.png")
                subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.2f}",
                                "-i", clip, "-frames:v", "1", p], capture_output=True)
                if not os.path.exists(p):
                    continue
                img = np.asarray(Image.open(p).convert("RGB"))
                h, w = img.shape[:2]
                sx, sy = w / 800.0, h / 1340.0
                for s, (cx, cy) in enumerate(SLOTS, 1):
                    box = (int((cx - HW) * sx), int((cy - HH) * sy), int((cx + HW) * sx), int((cy + HH) * sy))
                    tile = img[box[1]:box[3], box[0]:box[2]]
                    if tile.size == 0:
                        continue
                    scanned += 1
                    im = Image.fromarray(tile)
                    edge, sat = interior_stats(im)
                    if edge < 20.0 or sat < LIT_SAT:
                        continue
                    hsh = hashlib.md5(np.asarray(im.convert("L").resize((10, 10))).tobytes()).hexdigest()
                    if hsh in seen:
                        continue
                    seen.add(hsh)
                    name = f"L{kept:04d}"
                    im.save(os.path.join(a.out, f"{name}.png"))
                    with open(os.path.join(a.out, "index.tsv"), "a") as f:
                        f.write(f"{name}\t{os.path.basename(clip)}\t{t:.1f}\t{s}\n")
                    kept += 1

    print(f"scanned {scanned} slot-crops from {len(clips)} clips -> {kept} unique LIT tiles in {a.out}")


if __name__ == "__main__":
    main()
