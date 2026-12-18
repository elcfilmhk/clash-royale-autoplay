import os, glob, json, sys
import numpy as np
os.environ.setdefault("OMP_NUM_THREADS","1")
sys.path.insert(0,"tools")
from ssl_hand_embed import Encoder, crops, decode_frames, to_tensor, SLOTS, CY, HW, HH
import torch
from sklearn.cluster import KMeans

# ---------- 1. LEAKAGE AUDIT: replicate exact split logic ----------
allf = sorted(glob.glob(os.path.expanduser("~/.hermes/cra/videos/**/*_web.mp4"), recursive=True))
def split(n):
    files = allf[-n:]
    hold = set(files[::4])
    train = [f for f in files if f not in hold]
    return files, hold, train

for n in (20,16,8,4):
    files,hold,train = split(n)
    evalf = allf[-4:]   # eval --n 4 takes the LAST 4 of ALL files
    overlap = [os.path.basename(f) for f in evalf if f in set(train)]
    held_in_eval = [os.path.basename(f) for f in evalf if f in hold]
    print(f"train --n={n}: {len(files)} files, hold={len(hold)}, train={len(train)}")
    print(f"   eval(last4) present in TRAIN set: {len(overlap)}/4 -> {overlap}")
    print(f"   eval(last4) actually held out:    {len(held_in_eval)}/4 -> {held_in_eval}")

print("model file mtime:", os.path.getmtime("data/hand_ssl.pt"))
