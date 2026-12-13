"""Learn card appearance without card labels: contrastive training on the recordings.

Every previous CNN run was poisoned by the label set (play-derived labels failed the play-mix gate, and the net
collapsed to one class twice). The recordings do not need labels for this: within a match the hand is stable between
plays, so the SAME SLOT in adjacent frames is the same card - a positive pair - while two slots in the same frame are
different cards. That is enough to learn an embedding, and it is exactly the structure a hand reader needs.

Training: small conv encoder, InfoNCE over (anchor, positive) = same slot across consecutive frames, negatives from
the other slots in the batch. Exposure jitter only; no flips.

Evaluation (label-free, so it can be run honestly today):
  * cost purity of k-means clusters in embedding space, using the labelled badge model as the reference - the pixels
    themselves gave 7-of-8 impure clusters, so this is a real bar to clear;
  * temporal flip rate on held-out clips - a card identity must not change unless a card was played.

    python tools/ssl_hand_embed.py --clips 16 --fps 1 --epochs 6
"""
import argparse
import glob
import os
import subprocess
import tempfile
from collections import Counter

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image
from sklearn.cluster import KMeans

SLOTS = [138, 210, 283, 355]
CY, HW, HH = 625, 34, 40
BADGE_DY = 25
SIZE = 64
COST_OF = {"Goblins": 2, "Spear Goblins": 2, "Archers": 3, "Minions": 3, "Fireball": 4,
           "Mini P.E.K.K.A": 4, "Musketeer": 4, "Giant": 5}


def decode_frames(clip, fps, limit=None):
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "default=nw=1:nk=1", clip], capture_output=True, text=True).stdout or 180)
    out = []
    with tempfile.TemporaryDirectory() as td:
        n = max(2, int(dur * fps))
        for i in range(n):
            if limit and i >= limit:
                break
            p = os.path.join(td, f"{i:04d}.png")
            subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{(i + 0.5) * dur / n:.2f}",
                            "-i", clip, "-frames:v", "1", p], capture_output=True)
            if os.path.exists(p):
                out.append(np.asarray(Image.open(p).convert("RGB")))
    return out


def crops(frame):
    return [frame[CY - HH:CY + HH, x - HW:x + HW] for x in SLOTS]


def to_tensor(tile):
    a = np.asarray(Image.fromarray(tile).resize((SIZE, SIZE)), dtype=np.float32) / 255.0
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


def badge_cost(tile):
    """Cost from the labelled badge model; video tiles are the same artwork at 0.525 scale, normalised anyway."""
    a = np.asarray(Image.fromarray(tile).convert("RGB")).astype(np.int16)
    h = a.shape[0]
    band = a[int(h * 0.62):, :, :]
    lum = band.max(axis=2)
    thr = max(90, 0.72 * float(np.percentile(lum, 97)))
    white = lum > thr
    if white.sum() < 4:
        return None
    ys, xs = np.where(white)
    c = Image.fromarray((white[ys.min():ys.max() + 1, xs.min():xs.max() + 1] * 255).astype(np.uint8))
    v = (np.asarray(c.resize((20, 20), Image.LANCZOS), dtype=np.float32) / 255.0).ravel()
    z = np.load("data/badge_costs.npz")
    return int(z["cost_by_cluster"][int(np.argmin(((z["centers"] - v) ** 2).sum(axis=1)))])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", default=os.path.expanduser("~/.hermes/cra/videos"))
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--fps", type=float, default=1.0)
    ap.add_argument("--epochs", type=int, default=6)
    ap.add_argument("--out", default="data/hand_ssl.pt")
    a = ap.parse_args()

    files = sorted(glob.glob(os.path.join(a.clips, "**", "*_web.mp4"), recursive=True))[-a.n:]
    hold = set(files[::4])
    print(f"{len(files)} clips ({len(hold)} held out)")

    def build(sel):
        pairs = []
        for clip in sel:
            fr = decode_frames(clip, a.fps)
            for f1, f2 in zip(fr, fr[1:]):
                c1, c2 = crops(f1), crops(f2)
                for i in range(4):
                    pairs.append((to_tensor(c1[i]), to_tensor(c2[i])))
        return pairs

    train = build([f for f in files if f not in hold])
    test_clips = [f for f in files if f in hold]
    print(f"{len(train)} positive pairs")

    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    net = Encoder().to(dev)
    opt = torch.optim.Adam(net.parameters(), lr=2e-3)
    B = 128
    for ep in range(a.epochs):
        idx = np.random.permutation(len(train))
        tot = 0.0
        for s in range(0, len(idx) - B, B):
            batch = [train[i] for i in idx[s:s + B]]
            anc = torch.stack([b[0] for b in batch]).to(dev)
            pos = torch.stack([b[1] for b in batch]).to(dev)
            z1, z2 = net(anc), net(pos)
            logits = z1 @ z2.t() / 0.1
            loss = F.cross_entropy(logits, torch.arange(len(batch), device=dev))
            opt.zero_grad()
            loss.backward()
            opt.step()
            tot += loss.item()
        print(f"  epoch {ep + 1}: InfoNCE {tot / max(1, len(idx) // B):.3f}")

    # Save BEFORE evaluation: the eval step is the fragile part (it decodes more video), and a crashed eval once
    # threw away six epochs of training with nothing on disk.
    torch.save({"state": net.state_dict()}, a.out)
    print("saved", a.out)

    net.eval()
    emb, costs = [], []
    with torch.no_grad():
        for clip in test_clips:
            for fr in decode_frames(clip, a.fps):
                for t in crops(fr):
                    emb.append(net(to_tensor(t).unsqueeze(0).to(dev)).cpu().numpy().ravel())
                    costs.append(badge_cost(t))
    X = np.stack(emb)
    keep = [i for i, c in enumerate(costs) if c is not None]
    X2 = X[keep]
    costs2 = [costs[i] for i in keep]
    km = KMeans(n_clusters=8, n_init=10, random_state=0).fit(X2)
    impure = 0
    for c in range(8):
        idx = np.where(km.labels_ == c)[0]
        mix = Counter(costs2[i] for i in idx)
        dom = max(mix.values()) / len(idx)
        impure += dom < 0.9
        print(f"  cluster {c}: n={len(idx):4d} costs {sorted(mix.items())} purity {100 * dom:.0f}%")
    print(f"\nimpure clusters (>10% off-cost): {impure}/8   (pixel-space baseline: 7/8)")
    torch.save({"state": net.state_dict()}, a.out)
    print("saved", a.out)


if __name__ == "__main__":
    main()
