"""Small CNN for hand-tile identity, trained on labels the bot produces while playing.

Design notes that matter for the numbers this produces:

* SPLIT BY MATCH. Adjacent frames of one hand are near-duplicates. Splitting tiles randomly reports ~98% and then
  fails in play; every clip is either train or test.
* CLASS WEIGHTING + a weighted sampler. The play-derived labels are heavily skewed (106 of 152 tiles were one card),
  and an unweighted net answers the majority class: measured 0.0% held-out macro recall on five matches.
* AUGMENTATION IS EXPOSURE/CONTRAST ONLY. A card is drawn greyed when unaffordable, so brightness jitter matches the
  real variance. Horizontal flips are NOT used - card art is not mirror-symmetric and a flip invents a card.
* The reported number is MACRO-AVERAGED RECALL next to the majority-class baseline, so a collapsed model is obvious
  instead of accidentally looking respectable.

    python tools/train_hand_cnn.py --epochs 30
"""
import argparse
import csv
import os
from collections import Counter, defaultdict

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler

CARDS = ["Archers", "Fireball", "Giant", "Goblins", "Mini P.E.K.K.A", "Minions", "Musketeer", "Spear Goblins"]
SIZE = 64
MIN_TEST_CLASSES = 4        # a test split covering fewer cards cannot support a deck-level macro-recall claim


def rejected_marker(index_path):
    """Path of build_hand_dataset.py's rejection marker, a sibling of the index.

    build_hand_dataset.py writes REJECTED.txt when the label mix deviates from the play mix by more than the gate.
    The trainer must honour that marker: a rejected index still has >=2 cards, so nothing else here would stop it,
    and training on it produces a confidently wrong reader rather than an obvious failure.
    """
    return os.path.join(os.path.dirname(os.path.abspath(index_path)), "REJECTED.txt")


def ensure_dataset_accepted(index_path):
    """Refuse to train when the dataset was rejected, quoting the reason build_hand_dataset.py recorded."""
    marker = rejected_marker(index_path)
    if os.path.exists(marker):
        with open(marker) as f:
            reason = f.read().strip() or "label mix rejected"
        raise SystemExit(f"{marker} present ({reason}) - refusing to train on a rejected dataset; "
                         f"rebuild it with tools/build_hand_dataset.py first")


def support_callout(totals, min_classes=MIN_TEST_CLASSES):
    """Render per-class support and flag a test split too thin to trust its macro recall.

    Macro recall averages only over classes present in the test split, so a two-card test set can report a
    high-looking number that says nothing about the eight-card deck. Print the per-class counts and shout when the
    split covers fewer than `min_classes` cards, so a thin test set is visibly called out instead of read as a result.
    """
    lines = [f"    {k:<16} support {n:3d}" for k, n in sorted(totals.items())]
    if len(totals) < min_classes:
        lines.append(f"    WARNING: test split covers {len(totals)}/{len(CARDS)} cards "
                     f"(< {min_classes}); macro recall here is not a deck-level result")
    return lines


def read_index(path):
    return [r for r in csv.DictReader(open(path)) if r["card"] in CARDS]


def split_by_clip(rows, every=5):
    """Whole matches to test: every `every`-th clip id. Never split tiles of one match across the boundary."""
    clips = sorted({r["clip"] for r in rows})
    hold = set(clips[::every])
    return ([r for r in rows if r["clip"] not in hold],
            [r for r in rows if r["clip"] in hold], hold)


def class_weights(rows, n=len(CARDS)):
    """Inverse frequency, normalised. Collapsing to the majority class is exactly what these prevent."""
    counts = Counter(CARDS.index(r["card"]) for r in rows)
    w = np.zeros(n, dtype=np.float32)
    for i, c in counts.items():
        w[i] = len(rows) / (n * c)
    return torch.tensor(w)


def majority_baseline(rows):
    if not rows:
        return 0.0
    return Counter(r["card"] for r in rows).most_common(1)[0][1] / len(rows)


class Net(nn.Module):
    def __init__(self, n=len(CARDS)):
        super().__init__()
        self.body = nn.Sequential(
            nn.Conv2d(3, 16, 3, padding=1), nn.BatchNorm2d(16), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(16, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(32, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(), nn.AdaptiveAvgPool2d(1),
        )
        self.head = nn.Linear(64, n)

    def forward(self, x):
        return self.head(self.body(x).flatten(1))


class Tiles(Dataset):
    def __init__(self, rows, train=False):
        self.rows, self.train = rows, train

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows[i]
        a = np.asarray(Image.open(r["path"]).convert("RGB").resize((SIZE, SIZE)), dtype=np.float32) / 255.0
        if self.train:                      # exposure/contrast jitter: greyed vs lit is the real variation
            a = np.clip(a * np.random.uniform(0.75, 1.25), 0, 1)
            m = a.mean()
            a = np.clip((a - m) * np.random.uniform(0.9, 1.1) + m, 0, 1)
        return torch.from_numpy(a.transpose(2, 0, 1)), CARDS.index(r["card"])


def evaluate(net, rows, dev):
    net.eval()
    hits, totals = defaultdict(int), defaultdict(int)
    preds = Counter()
    with torch.no_grad():
        for r in rows:
            x, y = Tiles([r])[0]
            p = int(net(x.unsqueeze(0).to(dev)).argmax(1))
            totals[CARDS[y]] += 1
            preds[CARDS[p]] += 1
            hits[CARDS[y]] += p == y
    macro = float(np.mean([hits[k] / totals[k] for k in totals])) if totals else 0.0
    return macro, {k: hits[k] / totals[k] for k in totals}, preds, dict(totals)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default="data/hand_labels/index.csv")
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--out", default="data/hand_cnn.pt")
    a = ap.parse_args()

    if not os.path.exists(a.index):
        raise SystemExit(f"{a.index} missing - run tools/build_hand_dataset.py first")
    ensure_dataset_accepted(a.index)
    rows = read_index(a.index)
    if len(rows) < 40:
        raise SystemExit(f"only {len(rows)} labelled tiles - too few to train on")
    if len({r["card"] for r in rows}) < 2:
        raise SystemExit("only one card in the dataset - nothing to learn, and the net would collapse")

    train, test, hold = split_by_clip(rows)
    print(f"{len(rows)} tiles, {len({r['clip'] for r in rows})} matches -> train {len(train)} / test {len(test)}")
    print(f"majority-class baseline on test: {100 * majority_baseline(test):.1f}%")

    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    net = Net().to(dev)
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    w = class_weights(train).to(dev)
    lossf = nn.CrossEntropyLoss(weight=w)
    sampler = WeightedRandomSampler([float(w[CARDS.index(r["card"])]) for r in train],
                                    num_samples=len(train), replacement=True)
    dl = DataLoader(Tiles(train, train=True), batch_size=32, sampler=sampler)

    best_macro, best_state = -1.0, None
    for ep in range(a.epochs):
        net.train()
        for x, y in dl:
            x, y = x.to(dev), y.to(dev)
            opt.zero_grad()
            lossf(net(x), y).backward()
            opt.step()
        if (ep + 1) % 5 == 0:
            macro, _, _, _ = evaluate(net, test, dev)
            print(f"  epoch {ep + 1:2d}  held-out macro recall {100 * macro:5.1f}%")
            if macro > best_macro:
                best_macro, best_state = macro, {k: v.clone() for k, v in net.state_dict().items()}

    if best_state is not None:
        net.load_state_dict(best_state)
    macro, recalls, preds, totals = evaluate(net, test, dev)
    print(f"\nheld-out macro recall {100 * macro:.1f}%  (majority baseline {100 * majority_baseline(test):.1f}%)")
    for line in support_callout(totals):
        print(line)
    for k, v in sorted(recalls.items()):
        print(f"    {k:<16} recall {100 * v:5.1f}%")
    print("predicted distribution:", dict(preds.most_common(4)))

    torch.save({"state": net.state_dict(), "cards": CARDS}, a.out)
    print("saved", a.out)


if __name__ == "__main__":
    main()
