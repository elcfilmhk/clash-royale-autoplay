"""Head-to-head on identical data: the shipping matcher vs the trained CNN, tile by tile.

Until now the matcher was only ever scored by its margin gate on unlabelled frames. The play-log dataset gives real
labels, so the same 152 tiles can rank all three readers on one scale:

    histogram matcher (autoplay/cards_hist._art_features)   - what the bot uses today
    ORB keypoints (tools/orb_hand_gate.py's scorer)
    CNN (data/hand_cnn.pt, if trained)

Reported as top-1 accuracy and macro recall, next to the majority-class baseline, on the same tiles.

    python tools/reader_head_to_head.py
"""
import argparse
import csv
import glob
import os

import cv2
import numpy as np
import torch
from PIL import Image

from autoplay import cards, cards_hist
from tools.train_hand_cnn import CARDS, SIZE, Net, class_weights, majority_baseline, read_index


def hist_scores(img):
    q = cards_hist._art_features(img)
    return [cards_hist._feature_score(q, t) for t in TPL]


def orb_scores(img):
    orb = cv2.ORB_create(nfeatures=500)
    q = orb.detectAndCompute(np.asarray(img.convert("L")), None)[1]
    out = []
    for n in CARDS:
        d2 = ORB_T[n]
        if q is None or d2 is None or len(q) < 2 or len(d2) < 2:
            out.append(0)
            continue
        bf = cv2.BFMatcher(cv2.NORM_HAMMING)
        m = bf.knnMatch(q, d2, k=2)
        out.append(sum(1 for p in m if len(p) == 2 and p[0].distance < 0.75 * p[1].distance))
    return out


def cnn_pred(img, net, dev):
    a = np.asarray(img.convert("RGB").resize((SIZE, SIZE)), dtype=np.float32) / 255.0
    with torch.no_grad():
        return CARDS[int(net(torch.from_numpy(a.transpose(2, 0, 1)).unsqueeze(0).to(dev)).argmax(1))]


def main():
    global TPL, ORB_T
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default="data/hand_labels/index.csv")
    ap.add_argument("--cnn", default="data/hand_cnn.pt")
    a = ap.parse_args()

    rows = read_index(a.index)
    if not rows:
        raise SystemExit("no labelled tiles - run tools/build_hand_dataset.py")
    deck = Image.open("autoplay/deck1.png").convert("RGB")
    TPL = [cards_hist._template_features(n, deck, c, r) for n, _, c, r in cards.DECK]
    ORB_T = {n: cv2.ORB_create(nfeatures=500).detectAndCompute(
        np.asarray(Image.open(f"data/card_assets_150/{cards_hist._asset_slug(n)}.png").convert("L")), None)[1]
        for n in CARDS}

    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    net = None
    if os.path.exists(a.cnn):
        ck = torch.load(a.cnn, map_location=dev)
        net = Net().to(dev)
        net.load_state_dict(ck["state"])
        net.eval()

    res = {k: {"hit": 0, "tot": 0, "per": {}} for k in ("hist", "orb", "cnn")}
    for r in rows:
        img = Image.open(r["path"]).convert("RGB")
        truth = r["card"]
        preds = {"hist": CARDS[int(np.argmax(hist_scores(img)))],
                 "orb": CARDS[int(np.argmax(orb_scores(img)))]}
        if net is not None:
            preds["cnn"] = cnn_pred(img, net, dev)
        for k, p in preds.items():
            res[k]["tot"] += 1
            res[k]["hit"] += p == truth
            d = res[k]["per"].setdefault(truth, [0, 0])
            d[0] += p == truth
            d[1] += 1

    print(f"{len(rows)} labelled tiles   majority baseline {100 * majority_baseline(rows):.1f}%")
    for k in ("hist", "orb", "cnn"):
        v = res[k]
        if not v["tot"]:
            continue
        macro = float(np.mean([h / t for h, t in v["per"].values()]))
        print(f"\n{k}: top-1 {100 * v['hit'] / v['tot']:5.1f}%   macro recall {100 * macro:5.1f}%")
        for card, (h, t) in sorted(v["per"].items()):
            print(f"    {card:<16} {h}/{t}")


if __name__ == "__main__":
    main()
