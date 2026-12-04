"""Find the real hand-card x centres by tapping across the card bar.

Template matching against the deck screen does not transfer to the in-battle hand (measured: best correlation
0.04-0.17 for the real cards), and the colour-histogram matcher only says *which* card, not *where* it is. So the
slot centres in `senses.SLOTS` were a guess, and a tap 20-70 px off either plays the neighbouring card or
nothing at all.

This calibrates empirically inside a real battle: tap x positions across the bar one at a time and watch whether
the hand advances (a played card is replaced by the next one). Contiguous runs where the hand changed are the
cards; their midpoints are the slot centres.

    python tools/calibrate_hand.py            # needs an active battle
    python tools/calibrate_hand.py --write    # also patch senses.SLOTS

Cost: one match (~40 s of taps). Run it once per layout/device.
"""
import argparse
import os
import re
import subprocess
import sys
import time

import uiautomator2 as u2

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from autoplay.senses import Senses  # noqa: E402

SERIAL = os.environ.get("CRA_SERIAL", "R83W90N98RB")
Y = 1190
SENSES = os.path.join(ROOT, "autoplay", "senses.py")


def frame(runner_like=None):
    d = subprocess.run(["adb", "-s", SERIAL, "exec-out", "screencap"], capture_output=True, timeout=60).stdout
    import struct
    import numpy as np
    if len(d) < 16:
        raise RuntimeError("empty screencap")
    w, h = struct.unpack("<II", d[:8])
    px = np.frombuffer(d[16:16 + w * h * 4], dtype=np.uint8).reshape(h, w, 4)
    return px[:, :, :3].copy()


def hand_names(sen):
    st = sen.read(frame())
    return [h.get("name") for h in (st.get("hand") or [])], st


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=140)
    ap.add_argument("--stop", type=int, default=780)
    ap.add_argument("--step", type=int, default=20)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()

    d = u2.connect(SERIAL)
    sen = Senses()
    before, st = hand_names(sen)
    if st.get("elixir") is None:
        print("not in a battle (elixir unreadable) - start a match first")
        return 1
    print(f"hand before: {before}  elixir {st.get('elixir')}")

    hits = []
    for x in range(a.start, a.stop + 1, a.step):
        st = sen.read(frame())
        if st.get("elixir") is None:
            print("battle ended during calibration")
            break
        if (st.get("elixir") or 0) < 3:
            time.sleep(1.2)          # wait for elixir so every x gets a fair test
            st = sen.read(frame())
        h0 = [h.get("name") for h in (st.get("hand") or [])]
        try:
            d.click(x, Y)
        except Exception:
            continue
        time.sleep(0.45)
        st2 = sen.read(frame())
        h1 = [h.get("name") for h in (st2.get("hand") or [])]
        played = any(h0[i] != h1[i] for i in range(min(len(h0), len(h1))))
        print(f"  x={x:3} hand {'CHANGED -> card here' if played else 'unchanged'}")
        if played:
            hits.append(x)
        time.sleep(0.25)

    # contiguous hits -> card centres
    groups, cur = [], []
    for x in hits:
        if cur and x - cur[-1] > a.step * 1.5:
            groups.append(cur); cur = []
        cur.append(x)
    if cur:
        groups.append(cur)
    centres = [int(sum(g) / len(g)) for g in groups if len(g) >= 1]
    print(f"\ncard-centre estimates: {centres}")
    if a.write and len(centres) >= 4:
        c = centres[:4]
        src = open(SENSES).read()
        new = f"SLOTS = [{', '.join(f'({x}, {Y})' for x in c)}]"
        src = re.sub(r"SLOTS = \[.*?\]", new, src, count=1)
        open(SENSES, "w").write(src)
        print(f"wrote {new} into senses.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
