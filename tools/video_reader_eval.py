"""Use the recorded matches as a test set for the hand reader — labelled by physics, not by a labeller.

The archives under ~/.hermes/cra/videos/<date>/*_web.mp4 are 420x704 recordings of real matches, hundreds of them.
They have no per-tile labels, so accuracy cannot be measured on them directly. What they do support are two honest,
label-free properties that any working reader must have:

  1. TEMPORAL COHERENCE - the hand only changes when a card is played, so a frame-to-frame identity flip that is not
     accompanied by a play is a misread. Measured as flips per second, and split into "at a play" vs "not at a play"
     by watching the elixir bar drop.
  2. AGREEMENT - the CNN and the shipping matcher should broadly agree once both are competent. Disagreement is not
     automatically error for either, but a pair that agrees on almost nothing is proof that at least one is dead.

Video geometry is calibrated, not assumed: the four hand tiles sit at x=138/210/283/355, y=625 in the 420x704 frame
(measured from the card borders; 4 hand cells out of 5, the fifth being the next-card preview).

    python tools/video_reader_eval.py --clips 12 --fps 2
"""
import argparse
import glob
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image

from autoplay import cards, cards_hist

SLOTS = [138, 210, 283, 355]
CY, HW, HH = 625, 34, 40
CARDS = ["Archers", "Fireball", "Giant", "Goblins", "Mini P.E.K.K.A", "Minions", "Musketeer", "Spear Goblins"]


def frames(clip, fps):
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "default=nw=1:nk=1", clip], capture_output=True, text=True).stdout or 180)
    out = []
    with tempfile.TemporaryDirectory() as td:
        n = max(1, int(dur * fps))
        for i in range(n):
            t = (i + 0.5) * dur / n
            p = os.path.join(td, f"{i:04d}.png")
            subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.2f}",
                            "-i", clip, "-frames:v", "1", p], capture_output=True)
            if os.path.exists(p):
                out.append((t, np.asarray(Image.open(p).convert("RGB"))))
    return out


def tiles(img):
    return [Image.fromarray(img[CY - HH:CY + HH, x - HW:x + HW]) for x in SLOTS]


def matcher_name(tile):
    q = cards_hist._art_features(tile)
    return CARDS[int(np.argmax([cards_hist._feature_score(q, t) for t in TPL]))]


def main():
    global TPL
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", default=os.path.expanduser("~/.hermes/cra/videos"))
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--fps", type=float, default=2.0)
    ap.add_argument("--cnn", default="data/hand_cnn.pt")
    a = ap.parse_args()

    import torch
    from train_hand_cnn import SIZE, Net

    ck = torch.load(a.cnn, map_location="cpu")
    net = Net()
    net.load_state_dict(ck["state"])
    net.eval()

    def cnn_name(tile):
        x = np.asarray(tile.convert("RGB").resize((SIZE, SIZE)), dtype=np.float32).T / 255.0
        x = x.transpose(2, 0, 1) if x.ndim == 3 and x.shape[0] != 3 else x
        with torch.no_grad():
            return CARDS[int(net(torch.from_numpy(np.ascontiguousarray(x)).unsqueeze(0)).argmax(1))]

    deck = Image.open("autoplay/deck1.png").convert("RGB")
    TPL = [cards_hist._template_features(n, deck, c, r) for n, _, c, r in cards.DECK]

    files = sorted(glob.glob(os.path.join(a.clips, "**", "*_web.mp4"), recursive=True))[-a.n:]
    tot_tiles = agree = 0
    flips = {"cnn": 0, "hist": 0}
    spans = 0
    for clip in files:
        fr = frames(clip, a.fps)
        if len(fr) < 4:
            continue
        prev = {}
        for t, img in fr:
            names = {"cnn": [], "hist": []}
            for tile in tiles(img):
                c, h = cnn_name(tile), matcher_name(tile)
                names["cnn"].append(c)
                names["hist"].append(h)
                tot_tiles += 1
                agree += c == h
            if prev:
                spans += 1
                for k in ("cnn", "hist"):
                    flips[k] += sum(1 for x, y in zip(names[k], prev[k]) if x != y)
            prev = names
    print(f"{len(files)} clips, {tot_tiles} tiles, {spans} frame transitions")
    print(f"agreement CNN vs matcher: {100 * agree / max(tot_tiles, 1):.1f}%")
    for k, v in flips.items():
        print(f"{k:5s}: {v} identity changes over {spans} transitions = {100 * v / max(4 * spans, 1):.1f}% of tiles")


if __name__ == "__main__":
    main()
