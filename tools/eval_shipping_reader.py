"""End-to-end check of the SHIPPING reader on live frames, after the crop fix.

Everything here runs through autoplay.senses.Senses - the same code the bot uses in a match - so a number that improves
here improves play. Two label-free checks:

  impossible hands - the deck holds one copy of each card, so a 4-card hand can never repeat one
  no-play flips    - between frames where elixir did not move, the hand must not change

    python tools/eval_shipping_reader.py --frames /tmp/cra-daily/runs/frames
"""
import argparse
import glob
import os
import sys
from collections import Counter

import numpy as np
from PIL import Image

sys.path.insert(0, ".")
from autoplay.senses import Senses


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="/tmp/cra-daily/runs/frames")
    ap.add_argument("--limit", type=int, default=600)
    a = ap.parse_args()

    s = Senses()
    files = sorted(glob.glob(os.path.join(a.frames, "**", "*.jpg"), recursive=True))[:a.limit]
    dup = total = empty_slots = 0
    mix = Counter()
    prev = None
    flat_pairs = flat_changes = 0
    margins, gaps = [], []

    for f in files:
        img = np.asarray(Image.open(f).convert("RGB"))
        if img.shape[:2] != (1340, 800):
            continue
        st = s.read(img)
        hand = st.get("hand") or []
        if len(hand) != 4:
            continue
        names = [h["name"] for h in hand]
        real = [n for n in names if n != "EMPTY"]
        total += 1
        empty_slots += sum(1 for n in names if n == "EMPTY")
        if len(set(real)) < len(real):
            dup += 1
        mix.update(real)
        margins += [h["margin"] for h in hand]
        gaps.append(st.get("hand_gap", 0.0))

        el = st.get("elixir")
        if prev is not None and el is not None and prev[0] is not None and abs(el - prev[0]) < 0.15:
            flat_pairs += 1
            flat_changes += sum(1 for p, q in zip(names, prev[1]) if p != q)
        prev = (el, names)

    print(f"{total} frames read by the shipping reader")
    print(f"impossible hands (duplicate card among non-empty slots): {dup} = {100 * dup / max(total, 1):.1f}%")
    print(f"empty slots detected: {empty_slots} ({100 * empty_slots / max(total * 4, 1):.1f}% of slot-frames)")
    n = sum(mix.values())
    print("mix:", [(k, f"{100 * v / n:.0f}%") for k, v in mix.most_common(10)])
    print(f"mean per-slot margin {np.mean(margins):.3f} (p10 {np.percentile(margins, 10):.3f})  "
          f"mean hand gap {np.mean(gaps):.3f}")
    print(f"no-play frame pairs: identity changed on {flat_changes}/{flat_pairs * 4} slots = "
          f"{100 * flat_changes / max(flat_pairs * 4, 1):.1f}%")


if __name__ == "__main__":
    main()
