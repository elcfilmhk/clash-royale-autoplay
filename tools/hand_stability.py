"""How stable is the hand reading frame to frame? A label-free reliability measure.

Ground truth per frame does not exist, but a hand barely changes between frames: a card only leaves when it is
played. So if the decoder's assignment for slot k flips between consecutive frames, at least one of the two reads
is wrong. Flip rate is therefore a lower bound on the error rate, computable without any labelling.

Reported per clip:
  - frame-to-frame flip rate (slot keeps its card between frames)
  - how often the same card is assigned to two slots at once
  - mean top-2 margin
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, "/Users/jerryho/.hermes/cache/scratch/cra")
from autoplay.cards_hist import build_art, score_matrix_art  # noqa: E402
from autoplay.cards import DECK  # noqa: E402

ROOT = "/Users/jerryho/.hermes/cache/scratch/cra"
CENTRES = [273, 432, 591, 750]
CY, HW, HH = 1210, 62, 78
NATIVE_W, NATIVE_H = 800, 1340


def score_frame(path, tpl):
    img = Image.open(path).convert("RGB")
    w, h = img.size
    if (w, h) != (NATIVE_W, NATIVE_H):
        img = img.resize((NATIVE_W, NATIVE_H))
    return score_matrix_art(img, tpl, CENTRES, CY, HW, HH)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--frames", type=int, default=16)
    ap.add_argument("--start", type=float, default=40.0)
    ap.add_argument("--gap", type=float, default=1.0,
                    help="seconds between samples; 1.0 is the useful value - the hand cannot change that fast")
    args = ap.parse_args()

    tpl = build_art(os.path.join(ROOT, "autoplay", "deck1.png"))
    names = [t[0] for t in tpl]

    for clip in args.clips:
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                    "-of", "default=nw=1:nk=1", clip],
                                   capture_output=True, text=True).stdout or 175)
        prev = None
        flips = comps = total = 0
        margins = []
        dup = 0
        for i in range(args.frames):
            t = args.start + args.gap * i
            p = "/tmp/stab.png"
            subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.1f}",
                            "-i", clip, "-frames:v", "1", p], capture_output=True)
            if not os.path.exists(p):
                continue
            M = score_frame(p, tpl)
            # assignment: 4 slots -> 4 DISTINCT cards
            cost = -M
            rows, cols = linear_sum_assignment(cost)
            assign = [None] * 4
            for r, c in zip(rows, cols):
                assign[r] = names[c]
                row = M[r].copy()
                row[c] = -9
                margins.append(float(M[r][c] - row.max()))
            if len(set(assign)) < 4:
                dup += 1
            if prev is not None:
                for a, b in zip(prev, assign):
                    total += 1
                    flips += (a != b)
            prev = assign
        rate = 100 * flips / max(1, total)
        print(f"{os.path.basename(clip):28s} frames={args.frames} flip_rate={rate:5.1f}% "
              f"duplicate_cards={dup} mean_margin={np.mean(margins):+.3f}")


if __name__ == "__main__":
    main()
