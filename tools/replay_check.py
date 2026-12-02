"""Offline check: run the v3 engine over captured frames and print what it would play."""
import glob
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, "/Users/jerryho/repos/clash-royale-autoplay")
from autoplay import engine, strategy
from autoplay.senses import Senses

files = sorted(glob.glob("/Volumes/Mac_extended2/study/gesture/frames/f*.png"))
for v in ("v1", "v2", "v3"):
    s = strategy.get(v)
    sen = Senses()
    print(f"\n=== strategy v{s.version} ({s.name}) over {len(files)} frames")
    n = 0
    for f in files:
        st = sen.read(np.array(Image.open(f).convert("RGB")))
        act = engine.decide(st, s)
        if act:
            n += 1
            if n <= 6:
                print(f"  {f[-8:]}: {act['reason']:<46} -> {act['card']['name']} @{act['target']}")
    print(f"  actions over the sequence: {n}")
