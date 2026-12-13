"""Read the hand as a SEQUENCE, not frame by frame - which is how a match actually works.

Three facts the per-frame classifier throws away:
  * the deck has eight different cards, so the four cards in hand are distinct - a repeat is a guaranteed error
    (measured: 66.5% of frames contained an impossible duplicate)
  * between plays the hand does not change at all
  * a play removes one card and shifts the rest, so a hand "epoch" is stable until an elixir drop

This turns those into a decoder: group frames into epochs at elixir drops, average each slot's probabilities across
the epoch, then solve a 4-of-8 distinct assignment on the average. Output is one hand per epoch, which is what a
strategy decision actually consumes.

    python tools/hand_tracker.py --frames /tmp/cra-daily/runs/frames
"""
import argparse
import glob
import os
import sys

import numpy as np
import torch
from PIL import Image
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, ".")
from autoplay.senses import Senses
from train_hand_cnn2 import SIZE, Net

SLOTS = [(256, 1190), (396, 1190), (540, 1190), (676, 1190)]
HW, TOP, BOT = 70, 62, 34


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="/tmp/cra-daily/runs/frames")
    ap.add_argument("--model", default="data/hand_cnn2.pt")
    ap.add_argument("--limit", type=int, default=600)
    a = ap.parse_args()

    ck = torch.load(a.model, map_location="cpu")
    classes = ck["classes"]
    net = Net(len(classes))
    net.load_state_dict(ck["state"])
    net.eval()
    senses = Senses()

    files = sorted(glob.glob(os.path.join(a.frames, "**", "*.jpg"), recursive=True))[:a.limit]
    epochs, cur, prev_el = [], [], None
    per_frame = []                       # (frame_path, probs 4x8)

    for f in files:
        img = np.asarray(Image.open(f).convert("RGB"))
        if img.shape[:2] != (1340, 800):
            continue
        el = senses.read(img).get("elixir")
        tiles = [np.asarray(Image.fromarray(img[cy - TOP:cy + BOT, cx - HW:cx + HW]).convert("RGB")
                           .resize((SIZE, SIZE)), np.float32) / 255.0 for cx, cy in SLOTS]
        x = torch.from_numpy(np.transpose(np.stack(tiles), (0, 3, 1, 2)))
        with torch.no_grad():
            p = net(x).softmax(1).numpy()
        per_frame.append((f, p))
        if prev_el is not None and el is not None and el < prev_el - 0.5 and cur:
            epochs.append(cur)
            cur = []
        cur.append(p)
        prev_el = el
    if cur:
        epochs.append(cur)

    agree = total = 0
    hands = []
    for ep in epochs:
        avg = np.mean(np.stack(ep), axis=0)                 # 4 x 8, averaged over the epoch
        rows, cols = linear_sum_assignment(-np.log(avg + 1e-9))
        con = cols[rows.argsort()]
        hands.append(con)
        for p in ep:
            per_frame_ids = p.argmax(1)
            agree += int((per_frame_ids == con).sum())
            total += 4

    print(f"{len(epochs)} hand epochs over {len(per_frame)} frames "
          f"(mean {np.mean([len(e) for e in epochs]):.1f} frames each)")
    print(f"per-frame predictions agreeing with the epoch hand: {agree}/{total} = {100 * agree / max(total, 1):.1f}%")
    for i, h in enumerate(hands):
        print(f"  epoch {i + 1}: " + " | ".join(classes[c] for c in h))

    # does the epoch hand contain a card that already left? (it must not repeat within an epoch)
    dup = sum(1 for h in hands if len(set(h.tolist())) < 4)
    print(f"epochs containing a duplicate card: {dup}/{len(hands)} (must be 0 - the deck has no duplicates)")


if __name__ == "__main__":
    main()
