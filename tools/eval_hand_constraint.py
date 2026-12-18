"""The deck has eight different cards, so a hand of four can never repeat a card.

That is a hard constraint the per-frame classifier ignores, and every duplicate it emits is a guaranteed error. This
measures how often that happens and then applies the constraint properly: an assignment problem (4 slots x 8 cards,
maximise total log-probability) solved exactly with the Hungarian algorithm, which makes repeats impossible.

    python tools/eval_hand_constraint.py
"""
import argparse
import glob
import os
import sys
from collections import Counter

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

    dup_frames = total = 0
    mix_raw, mix_con = Counter(), Counter()
    prev = None
    flat_pairs = flat_changes = 0

    for f in files:
        img = np.asarray(Image.open(f).convert("RGB"))
        if img.shape[:2] != (1340, 800):
            continue
        el = senses.read(img).get("elixir")
        tiles = [np.asarray(Image.fromarray(img[cy - TOP:cy + BOT, cx - HW:cx + HW]).convert("RGB")
                           .resize((SIZE, SIZE)), np.float32) / 255.0 for cx, cy in SLOTS]
        x = torch.from_numpy(np.transpose(np.stack(tiles), (0, 3, 1, 2)))
        with torch.no_grad():
            logp = net(x).log_softmax(1).numpy()

        raw = logp.argmax(1)
        if len(set(raw.tolist())) < 4:
            dup_frames += 1
        total += 1
        mix_raw.update(classes[i] for i in raw)

        # exact constrained assignment: 4 slots to 8 cards, distinct cards, maximise total log-probability
        rows, cols = linear_sum_assignment(-logp)
        con = cols[rows.argsort()]
        mix_con.update(classes[i] for i in con)

        if prev is not None and el is not None and prev[0] is not None and abs(el - prev[0]) < 0.15:
            flat_pairs += 1
            flat_changes += sum(1 for p, q in zip(con, prev[1]) if p != q)
        prev = (el, con)

    print(f"{total} frames")
    print(f"frames whose raw prediction repeats a card (impossible in this deck): {dup_frames} = "
          f"{100 * dup_frames / max(total, 1):.1f}%")
    n = sum(mix_raw.values())
    print("raw mix:", [(k, f"{100 * v / n:.0f}%") for k, v in mix_raw.most_common(8)])
    n = sum(mix_con.values())
    print("constrained mix:", [(k, f"{100 * v / n:.0f}%") for k, v in mix_con.most_common(8)])
    print(f"no-play frame pairs: constrained identity changed on {flat_changes}/{flat_pairs * 4} slots = "
          f"{100 * flat_changes / max(flat_pairs * 4, 1):.1f}% (target ~0%)")


if __name__ == "__main__":
    main()
