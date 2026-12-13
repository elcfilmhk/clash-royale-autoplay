"""Score the synthetic-trained CNN on REAL live frames, where ground truth is physics rather than labels.

Synthetic test accuracy is not evidence: the tiles were rendered from the same art the templates came from. What
matters is behaviour on the bot's own screen. Two properties are checkable without labels, and a reader that fails
either cannot be trusted in a match:

  stability - between two frames where the elixir did not move, no play happened, so the predicted hand must not change
  coverage  - across a whole block all eight cards should appear; a model that names four of them is guessing

    python tools/eval_cnn2_real.py --frames /tmp/cra-daily/runs/frames
"""
import argparse
import glob
import os
import sys
from collections import Counter

import numpy as np
import torch
from PIL import Image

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
    print(f"{len(files)} live frames")

    prev = None
    flat_pairs = flat_changes = 0
    drop_pairs = drop_changes = 0
    preds = Counter()
    conf_all = []

    for f in files:
        img = np.asarray(Image.open(f).convert("RGB"))
        if img.shape[:2] != (1340, 800):
            continue
        st = senses.read(img)
        el = st.get("elixir")
        tiles = []
        for cx, cy in SLOTS:
            t = Image.fromarray(img[cy - TOP:cy + BOT, cx - HW:cx + HW]).convert("RGB")
            tiles.append(np.asarray(t.resize((SIZE, SIZE)), np.float32) / 255.0)
        x = torch.from_numpy(np.transpose(np.stack(tiles), (0, 3, 1, 2)))
        with torch.no_grad():
            logits = net(x)
            prob = logits.softmax(1)
        ids = prob.argmax(1).tolist()
        conf = prob.max(1).values.tolist()
        conf_all += conf
        preds.update(classes[i] for i in ids)

        if prev is not None and el is not None and prev[0] is not None:
            changed = sum(1 for p, q in zip(ids, prev[1]) if p != q)
            if abs(el - prev[0]) < 0.15:
                flat_pairs += 1
                flat_changes += changed
            elif el < prev[0] - 0.5:
                drop_pairs += 1
                drop_changes += changed
        prev = (el, ids)

    n = sum(preds.values())
    print("predicted mix:", [(k, f"{100 * v / n:.0f}%") for k, v in preds.most_common()])
    print(f"classes used: {len(preds)}/{len(classes)}")
    print(f"mean confidence {np.mean(conf_all):.2f}  (p10 {np.percentile(conf_all, 10):.2f})")
    print(f"no-play frame pairs: identity changed on {flat_changes}/{flat_pairs * 4} slots "
          f"= {100 * flat_changes / max(flat_pairs * 4, 1):.1f}%   (target ~0%)")
    print(f"play frame pairs:    changed on {drop_changes}/{drop_pairs * 4} slots "
          f"= {100 * drop_changes / max(drop_pairs * 4, 1):.1f}%   (target ~25% when one card is played)")


if __name__ == "__main__":
    main()
