"""Does the self-supervised embedding stabilise hand identity? Label-free check on held-out clips.

The badge model failed independent validation (docs/BADGE-VALIDATION.md), so scoring clusters against it is circular.
The honest label-free property is TEMPORAL COHERENCE: between two frames with no play, the hand does not change, so a
reader that flips identity there is wrong by physics, not by annotation.

This compares three representations on identical held-out frames:
    pixels   - raw 64x64 RGB vectors, k-means
    embed    - the InfoNCE encoder, k-means on its 64-d output
Both are assigned per tile, and we count how often a tile's cluster id changes between consecutive frames.

    python tools/ssl_embed_eval.py --clips 4 --fps 1
"""
import argparse
import glob
import os

import numpy as np
import torch
from PIL import Image
from sklearn.cluster import KMeans

from ssl_hand_embed import Encoder, crops, decode_frames, to_tensor
from autoplay import cards, cards_hist


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", default=os.path.expanduser("~/.hermes/cra/videos"))
    ap.add_argument("--n", type=int, default=4, help="ignored; kept for compatibility")
    ap.add_argument("--train-n", type=int, default=16, help="number of clips the training run used (hold = every 4th)")
    ap.add_argument("--fps", type=float, default=1.0)
    ap.add_argument("--model", default="data/hand_ssl.pt")
    a = ap.parse_args()

    # LEAKAGE BUG (found by review 2026-12-13): this used sorted(glob)[-n:], i.e. the contiguous tail of the corpus,
    # while training held out files[::4] from the last --n clips. Three of the "held-out" clips were therefore in the
    # training set. The hold set is now derived exactly as ssl_hand_embed.py derives it, and --train-n must match the
    # training run.
    corpus = sorted(glob.glob(os.path.join(a.clips, "**", "*_web.mp4"), recursive=True))[-a.train_n:]
    files = [f for f in corpus if f in set(corpus[::4])]
    if not files:
        raise SystemExit("no held-out clips - pass --train-n equal to the value used for training")
    frames = [(c, decode_frames(c, a.fps)) for c in files]
    print(f"{len(files)} clips, {sum(len(f) for _, f in frames)} frames")

    # The encoder, not the raw tensor: an earlier version of this file compared pixels against pixels and reported
    # identical flip rates for both - a silent no-op that looked like a result.
    net = Encoder()
    net.load_state_dict(torch.load(a.model, map_location="cpu")["state"])
    net.eval()

    deck = Image.open("autoplay/deck1.png").convert("RGB")
    tpl = [cards_hist._template_features(n, deck, c, r) for n, _, c, r in cards.DECK]
    names = [n for n, _, _, _ in cards.DECK]

    pix, emb, mat = [], [], []
    with torch.no_grad():
        for _, fr in frames:
            for f in fr:
                for t in crops(f):
                    pix.append(np.asarray(Image.fromarray(t).resize((64, 64)), dtype=np.float32).ravel() / 255.0)
                    emb.append(net(to_tensor(t).unsqueeze(0)).numpy().ravel())
                    q = cards_hist._art_features(Image.fromarray(t))
                    mat.append(int(np.argmax([cards_hist._feature_score(q, x) for x in tpl])))
    P = np.stack(pix)
    E = np.stack(emb)
    print(f"{len(P)} tiles; pixel dim {P.shape[1]}, embed dim {E.shape[1]}")

    kp = KMeans(n_clusters=8, n_init=10, random_state=0).fit(P)
    ke = KMeans(n_clusters=8, n_init=10, random_state=0).fit(E)
    print("pixel cluster sizes", np.bincount(kp.labels_, minlength=8).tolist())
    print("embed cluster sizes", np.bincount(ke.labels_, minlength=8).tolist())

    def flip_rate(labels):
        i, flips, trans = 0, 0, 0
        for _, fr in frames:
            prev = None
            for _ in fr:
                cur = labels[i:i + 4]
                i += 4
                if prev is not None:
                    flips += int((cur != prev).sum())
                    trans += 4
                prev = cur
        return flips, trans

    mat_lab = np.array(mat)
    for name, lab in (("pixels", kp.labels_), ("embed", ke.labels_), ("matcher", mat_lab)):
        f, t = flip_rate(lab)
        print(f"{name:7s}: {f}/{t} tile identities change between consecutive frames = {100 * f / t:.1f}%")


if __name__ == "__main__":
    main()
