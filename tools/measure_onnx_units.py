"""Does the ONNX unit detector see enemy troops the HP-bar detector misses?

Why this exists
---------------
The live logs are full of `[sense] frames=180 enemy=0 threats=0` and
`defence-starved: 1 defends in 201s`. The architecture doc records that the
HP-bar detector is blind during real pushes (measured 0-1 enemy units on frames
containing a P.E.K.K.A) and that an ONNX detector exists to supply the missing
ones - but it is opt-in via `CRA_ONNX_UNITS=1`, and no ladder run in this repo has
ever set it. So the strategy has been running with no threat picture at all.

This measures the gap on recorded frames: same frames, HP-bar path only vs HP-bar
plus ONNX. The number that matters is how many frames go from `enemy=0` to
`enemy>=1`, because a threat gate with nothing to gate on cannot defend.

    python tools/measure_onnx_units.py --frames runs/frames --limit 240
"""
import argparse
import glob
import json
import os
import sys
import time

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def collect(frames_dir, limit):
    paths = sorted(glob.glob(os.path.join(frames_dir, "**", "*.jpg"), recursive=True))
    if not paths:
        paths = sorted(glob.glob(os.path.join(frames_dir, "**", "*.png"), recursive=True))
    return paths[:limit]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default=os.path.join(ROOT, "runs", "frames"))
    ap.add_argument("--limit", type=int, default=240)
    a = ap.parse_args()

    paths = collect(a.frames, a.limit)
    if not paths:
        print(f"no frames under {a.frames}")
        return 1

    from autoplay.senses import Senses

    # --- pass 1: HP-bar detector only (the shipping default) ---
    senses = Senses()
    bar_rows = []
    for p in paths:
        img = np.asarray(Image.open(p).convert("RGB"))
        st = senses.read(img)
        bar_rows.append((len(st.get("enemy_units") or []), len(st.get("threats") or [])))

    # --- pass 2: HP-bar detector + ONNX second opinion ---
    os.environ["CRA_ONNX_UNITS"] = "1"
    import importlib
    import autoplay.senses as senses_mod
    importlib.reload(senses_mod)
    try:
        from autoplay import onnx_units
        print("onnx model:", onnx_units.MODEL_PATH)
    except Exception as e:
        print("onnx unavailable:", e)
        return 2
    senses2 = senses_mod.Senses()
    onnx_rows = []
    t0 = time.time()
    for p in paths:
        img = np.asarray(Image.open(p).convert("RGB"))
        st = senses2.read(img)
        onnx_rows.append((len(st.get("enemy_units") or []), len(st.get("threats") or [])))
    dt = (time.time() - t0) / max(1, len(paths))

    bar_e = [r[0] for r in bar_rows]
    bar_t = [r[1] for r in bar_rows]
    onnx_e = [r[0] for r in onnx_rows]
    onnx_t = [r[1] for r in onnx_rows]

    def frames_with(vals):
        return sum(1 for v in vals if v > 0)

    print(f"\nframes measured: {len(paths)}   ({dt*1000:.0f} ms/frame with ONNX)")
    print(f"{'':22} {'HP-bar only':>12} {'+ONNX':>12}")
    print(f"{'frames enemy>=1':22} {frames_with(bar_e):>12} {frames_with(onnx_e):>12}")
    print(f"{'frames threats>=1':22} {frames_with(bar_t):>12} {frames_with(onnx_t):>12}")
    print(f"{'mean enemy units':22} {sum(bar_e)/len(bar_e):>12.2f} {sum(onnx_e)/len(onnx_e):>12.2f}")
    print(f"{'mean threat units':22} {sum(bar_t)/len(bar_t):>12.2f} {sum(onnx_t)/len(onnx_t):>12.2f}")
    gained = sum(1 for b, o in zip(bar_e, onnx_e) if b == 0 and o > 0)
    print(f"\nframes where ONNX turned a blind 0 into a detection: {gained}"
          f" / {sum(1 for b in bar_e if b == 0)} blind frames")

    out = dict(frames=len(paths), ms_per_frame=dt * 1000,
               bar=dict(enemy=frames_with(bar_e), threats=frames_with(bar_t),
                        mean_enemy=sum(bar_e) / len(bar_e), mean_threat=sum(bar_t) / len(bar_t)),
               onnx=dict(enemy=frames_with(onnx_e), threats=frames_with(onnx_t),
                         mean_enemy=sum(onnx_e) / len(onnx_e), mean_threat=sum(onnx_t) / len(onnx_t)),
               newly_detected=gained)
    with open(os.path.join(ROOT, "runs", "onnx_units_measure.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("wrote runs/onnx_units_measure.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
