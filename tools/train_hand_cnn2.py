"""Train the 8-card hand classifier on synthetic tiles, with a split that is honest.

Two mistakes in the earlier supervised run are fixed here by construction:
  * no early stopping on the test set - model selection uses VAL, and TEST is scored once at the end;
  * labels are exact (they are the asset the render was built from), so nothing is inferred from play logs.

    python tools/train_hand_cnn2.py --epochs 12
"""
import argparse
import glob
import json
import os

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image

SIZE = 64


class Net(nn.Module):
    def __init__(self, n_classes):
        super().__init__()
        self.body = nn.Sequential(
            nn.Conv2d(3, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(32, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(64, 128, 3, padding=1), nn.BatchNorm2d(128), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(128, 128, 3, padding=1), nn.BatchNorm2d(128), nn.ReLU(), nn.AdaptiveAvgPool2d(1),
        )
        self.head = nn.Linear(128, n_classes)

    def forward(self, x):
        return self.head(self.body(x).flatten(1))


def load(paths):
    X = np.zeros((len(paths), SIZE, SIZE, 3), np.float32)
    for i, p in enumerate(paths):
        X[i] = np.asarray(Image.open(p).convert("RGB").resize((SIZE, SIZE)), np.float32) / 255.0
    return X


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="data/synth_hand")
    ap.add_argument("--epochs", type=int, default=12)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--out", default="data/hand_cnn2.pt")
    a = ap.parse_args()

    classes = sorted(d for d in os.listdir(a.root) if os.path.isdir(os.path.join(a.root, d)))
    files, ys = [], []
    for ci, c in enumerate(classes):
        for p in sorted(glob.glob(os.path.join(a.root, c, "*.jpg"))):
            files.append(p)
            ys.append(ci)
    ys = np.array(ys)
    rng = np.random.RandomState(0)
    idx = rng.permutation(len(files))

    # 70 / 15 / 15, stratified by construction because every class contributes equally
    n = len(idx)
    tr, va, te = idx[:int(0.7 * n)], idx[int(0.7 * n):int(0.85 * n)], idx[int(0.85 * n):]
    print(f"{n} tiles, {len(classes)} classes: train {len(tr)}, val {len(va)}, test {len(te)}")

    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    net = Net(len(classes)).to(dev)
    opt = torch.optim.Adam(net.parameters(), lr=2e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=a.epochs)

    def batches(sel, bs, shuffle):
        order = np.random.permutation(sel) if shuffle else sel
        for i in range(0, len(order), bs):
            chunk = order[i:i + bs]
            x = torch.from_numpy(np.transpose(load([files[j] for j in chunk]), (0, 3, 1, 2))).to(dev)
            y = torch.from_numpy(ys[chunk]).long().to(dev)
            yield x, y

    def accuracy(sel):
        net.eval()
        correct = total = 0
        with torch.no_grad():
            for x, y in batches(sel, 128, False):
                correct += int((net(x).argmax(1) == y).sum())
                total += len(y)
        return correct / max(total, 1)

    best_val, best_state = -1, None
    for ep in range(a.epochs):
        net.train()
        tot = steps = 0
        for x, y in batches(tr, a.batch, True):
            loss = F.cross_entropy(net(x), y, label_smoothing=0.05)
            opt.zero_grad()
            loss.backward()
            opt.step()
            tot += float(loss)
            steps += 1
        sched.step()
        v = accuracy(va)
        print(f"  epoch {ep + 1}: loss {tot / max(steps, 1):.3f}  val {v * 100:.1f}%", flush=True)
        if v > best_val:
            best_val, best_state = v, {k: t.detach().clone() for k, t in net.state_dict().items()}
    net.load_state_dict(best_state)
    test = accuracy(te)
    print(f"val (model-selection) {best_val * 100:.1f}%   TEST {test * 100:.1f}%")
    torch.save({"state": net.state_dict(), "classes": classes}, a.out)
    print("saved", a.out)


if __name__ == "__main__":
    main()
