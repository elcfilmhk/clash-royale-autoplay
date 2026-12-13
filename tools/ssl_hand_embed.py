"""Self-supervised hand encoder, v2 — with negatives that are actually different cards.

v1 used in-batch negatives over pairs drawn from many matches: for a given slot, most "negatives" were THE SAME CARD
a second later. The loss then pulled identical cards together and pushed them apart at the same time, which is why
the embedding only modestly beat raw pixels.

The hand supplies clean structure instead: four slots in one frame are four DIFFERENT cards. So a batch item is one
frame-pair (4 tiles at t, 4 at t+1) and the similarity matrix is 8x8 inside it:

    indices 0-3 = slots at t        4-7 = the same slots at t+1
    positives: i <-> i+4             negatives: every other cell = a different card

Augmentation on each view independently: exposure/contrast jitter (an unaffordable card is drawn greyed, and the
encoder must not learn affordability) plus a few pixels of translation, since the tile window is hand-measured.

Evaluation stays label-free and lives in tools/ssl_embed_eval.py (temporal flip rate on held-out clips).

    python tools/ssl_hand_embed.py --n 20 --fps 1 --epochs 8
"""
import argparse
import glob
import os
import subprocess
import tempfile

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image

SLOTS = [138, 210, 283, 355]
CY, HW, HH = 625, 34, 40
SIZE = 64


def decode_frames(clip, fps):
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "default=nw=1:nk=1", clip], capture_output=True, text=True).stdout or 180)
    out = []
    with tempfile.TemporaryDirectory() as td:
        n = max(2, int(dur * fps))
        for i in range(n):
            p = os.path.join(td, f"{i:04d}.png")
            subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{(i + 0.5) * dur / n:.2f}",
                            "-i", clip, "-frames:v", "1", p], capture_output=True)
            if os.path.exists(p):
                out.append(np.asarray(Image.open(p).convert("RGB")))
    return out


def crops(frame, jitter=0):
    out = []
    for x in SLOTS:
        dx = np.random.randint(-jitter, jitter + 1) if jitter else 0
        dy = np.random.randint(-jitter, jitter + 1) if jitter else 0
        out.append(frame[CY - HH + dy:CY + HH + dy, x - HW + dx:x + HW + dx])
    return out


def to_tensor(tile, augment=False):
    a = np.asarray(Image.fromarray(tile).resize((SIZE, SIZE)), dtype=np.float32) / 255.0
    if augment:
        a = np.clip(a * np.random.uniform(0.70, 1.30), 0, 1)
        m = a.mean()
        a = np.clip((a - m) * np.random.uniform(0.85, 1.15) + m, 0, 1)
    return torch.from_numpy(a.transpose(2, 0, 1))


class Encoder(nn.Module):
    def __init__(self, dim=64):
        super().__init__()
        self.body = nn.Sequential(
            nn.Conv2d(3, 24, 3, padding=1), nn.BatchNorm2d(24), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(24, 48, 3, padding=1), nn.BatchNorm2d(48), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(48, 96, 3, padding=1), nn.BatchNorm2d(96), nn.ReLU(), nn.AdaptiveAvgPool2d(1),
        )
        self.head = nn.Linear(96, dim)

    def forward(self, x):
        return F.normalize(self.head(self.body(x).flatten(1)), dim=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", default=os.path.expanduser("~/.hermes/cra/videos"))
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--fps", type=float, default=1.0)
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--out", default="data/hand_ssl.pt")
    a = ap.parse_args()

    files = sorted(glob.glob(os.path.join(a.clips, "**", "*_web.mp4"), recursive=True))[-a.n:]
    hold = set(files[::4])
    train_files = [f for f in files if f not in hold]
    print(f"{len(files)} clips ({len(train_files)} train, {len(hold)} held out)")

    pairs = []
    for clip in train_files:
        fr = decode_frames(clip, a.fps)
        for f1, f2 in zip(fr, fr[1:]):
            pairs.append((crops(f1), crops(f2)))
    print(f"{len(pairs)} frame pairs")

    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    net = Encoder().to(dev)
    opt = torch.optim.Adam(net.parameters(), lr=2e-3)
    B = 32
    tgt = torch.tensor([4, 5, 6, 7, 0, 1, 2, 3], device=dev)

    for ep in range(a.epochs):
        idx = np.random.permutation(len(pairs))
        tot, steps = 0.0, 0
        for s in range(0, len(idx) - B, B):
            batch = [pairs[i] for i in idx[s:s + B]]
            tiles = []
            for a4, b4 in batch:
                tiles.extend(to_tensor(t, augment=True) for t in a4)
                tiles.extend(to_tensor(t, augment=True) for t in b4)
            z = net(torch.stack(tiles).to(dev)).view(B, 8, -1)      # [pair][view*4+slot][dim]
            sim = torch.einsum("bid,bjd->bij", z, z) / 0.1
            loss = F.cross_entropy(sim.reshape(B * 8, 8), tgt.repeat(B))
            opt.zero_grad()
            loss.backward()
            opt.step()
            tot += float(loss)
            steps += 1
        print(f"  epoch {ep + 1}: InfoNCE {tot / max(steps, 1):.3f}")

    torch.save({"state": net.state_dict()}, a.out)
    print("saved", a.out)


if __name__ == "__main__":
    main()
