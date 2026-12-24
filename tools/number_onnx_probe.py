"""Can the ONNX number CNN read the elixir-cost badge? Compare it against the clustering approach.

`number.onnx` ships with ClashRoyaleBuildABot: input [10, 3, 64, 64], output [10, 252, 15] - a CTC-style text head
(252 timesteps, 15 classes incl. blank). We already have a hand-built reader for the same job: threshold the white
digit inside the purple badge, cluster the bitmaps, and label the clusters from the deck's cost proportions. That one
reproduces the deck's 2:2:3:1 split within 0.07, but it needs a k-means fit and a labelling pass.

This runs the CNN on the four badges of the committed evidence frames, whose hand is known from the unit tests -
Giant(5), Minions(3), Fireball(4), Knight(3) - and prints the decoded digits next to the expected costs.

    python tools/number_onnx_probe.py
"""
import numpy as np
from PIL import Image

import onnxruntime as ort

FRAME = "docs/evidence/hand_decoder/all_affordable.png"
SLOTS = [(256, 1190), (396, 1190), (540, 1190), (676, 1190)]
BADGE = (-20, 46, 20, 78)
EXPECT_COST = [5, 3, 4, 3]          # Giant, Minions, Fireball, Knight
MODEL = "/Users/jerryho/.hermes/cra/models/number.onnx"


def decode(logits):
    """Greedy CTC: argmax per timestep, collapse repeats, drop blank (class 0)."""
    idx = logits.argmax(axis=-1)
    out, prev = [], -1
    for i in idx:
        if i != prev and i != 0:
            out.append(int(i))
        prev = i
    return out


def main():
    img = Image.open(FRAME).convert("RGB")
    sess = ort.InferenceSession(MODEL, providers=["CPUExecutionProvider"])
    iname = sess.get_inputs()[0].name

    crops = []
    for cx, cy in SLOTS:
        badge = img.crop((cx + BADGE[0], cy + BADGE[1], cx + BADGE[2], cy + BADGE[3]))
        crops.append(badge.resize((64, 64), Image.LANCZOS))

    batch = np.zeros((10, 3, 64, 64), dtype=np.float32)
    for i, c in enumerate(crops):
        a = np.asarray(c, dtype=np.float32) / 255.0
        batch[i] = a.transpose(2, 0, 1)

    out = sess.run(None, {iname: batch})[0]
    print("output", out.shape)
    for i, (cx, cy) in enumerate(SLOTS):
        logits = out[i]
        classes = decode(logits)
        best = logits.max(axis=-1)
        print(f"slot {i + 1}: expected cost {EXPECT_COST[i]}  classes {classes[:6]}  "
              f"max prob {best.max():.2f}  mean {best.mean():.2f}")


if __name__ == "__main__":
    main()
