"""Independently stress-test tools/ssl_embed_eval.py: per-clip counts, bootstrap CI, play/no-play split.

Same model, same k-means, same tile pipeline as ssl_embed_eval.py, but records per-clip per-edge flip counts
and elixir so we can (a) bootstrap over clips and (b) split flips by whether a play happened.

Usage:
  python analysis/ssl_embed_stress.py --n 8           # prints table for n clips
  python analysis/ssl_embed_stress.py --n 8 --dump out_8.json
"""
import argparse
import glob
import json
import os
import sys
import time

import numpy as np
import torch
from PIL import Image
from sklearn.cluster import KMeans

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from ssl_hand_embed import Encoder, crops, decode_frames, to_tensor  # noqa: E402
from autoplay import cards, cards_hist  # noqa: E402

# elixir bar measured on 420x704 _web frames: full span x 49..390 at y ~= 692
ELIX_ROW = (688, 700)
ELIX_LEFT = 49.0
ELIX_SPAN = 341.0


def read_elixir(img):
    a = img.astype(np.int32)
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    pink = (R > 160) & (B > 120) & (G < 150) & (R - G > 55) & (B - G > 20)
    for y in range(*ELIX_ROW):
        cols = np.where(pink[y])[0]
        if len(cols) > 60:
            right = float(np.percentile(cols, 99.0))
            return round(max(0.0, min(10.0, (right - ELIX_LEFT) / ELIX_SPAN * 10)), 2)
    return None


def analyse(files, model="data/hand_ssl.pt", fps=1.0):
    net = Encoder()
    net.load_state_dict(torch.load(model, map_location="cpu")["state"])
    net.eval()

    deck = Image.open("autoplay/deck1.png").convert("RGB")
    tpl = [cards_hist._template_features(n, deck, c, r) for n, _, c, r in cards.DECK]

    # decode all clips first, record per-clip timing
    decoded = []
    t_decode = []
    for c in files:
        t0 = time.time()
        fr = decode_frames(c, fps)
        t_decode.append(time.time() - t0)
        decoded.append((c, fr))

    # per-tile features for all frames, keeping per-clip/per-edge structure
    # per clip: list of frames; per frame: 4 tiles -> (pix, emb, matcher)
    pix, emb, mat = [], [], []
    clip_tiles = []          # clip_tiles[i] = list of per-frame [4 idx into pix]
    t_infer = []
    with torch.no_grad():
        for ci, (c, fr) in enumerate(decoded):
            t0 = time.time()
            per_frame = []
            for f in fr:
                idxs = []
                for t in crops(f):
                    idxs.append(len(pix))
                    pix.append(np.asarray(Image.fromarray(t).resize((64, 64)), dtype=np.float32).ravel() / 255.0)
                    emb.append(net(to_tensor(t).unsqueeze(0)).numpy().ravel())
                    q = cards_hist._art_features(Image.fromarray(t))
                    mat.append(int(np.argmax([cards_hist._feature_score(q, x) for x in tpl])))
                per_frame.append(idxs)
            clip_tiles.append(per_frame)
            t_infer.append(time.time() - t0)

    P = np.stack(pix)
    E = np.stack(emb)
    kp = KMeans(n_clusters=8, n_init=10, random_state=0).fit(P)
    ke = KMeans(n_clusters=8, n_init=10, random_state=0).fit(E)
    mat_lab = np.array(mat)
    labels = {"pixels": kp.labels_, "embed": ke.labels_, "matcher": mat_lab}

    # per clip: list of edges. edge = between frame k and k+1.
    # record flips (per rep, 4 slots) and elixir delta
    clips_data = []
    for ci, (c, fr) in enumerate(decoded):
        elx = [read_elixir(f) for f in fr]
        edges = []
        pf = clip_tiles[ci]
        for k in range(len(pf) - 1):
            cur, nxt = pf[k], pf[k + 1]
            e = {}
            for name, lab in labels.items():
                e[name] = int(sum(int(lab[a] != lab[b]) for a, b in zip(cur, nxt)))
            drop = None
            if elx[k] is not None and elx[k + 1] is not None:
                drop = elx[k] - elx[k + 1]      # positive = elixir fell = a play
            e["drop"] = drop
            e["is_play"] = bool(drop is not None and drop > 0.5)
            edges.append(e)
        clips_data.append({
            "clip": c,
            "frames": len(fr),
            "decode_s": round(t_decode[ci], 2),
            "infer_s": round(t_infer[ci], 2),
            "edges": edges,
        })

    return {"files": files, "clips": clips_data,
            "cluster_sizes": {"pixel": np.bincount(kp.labels_, minlength=8).tolist(),
                              "embed": np.bincount(ke.labels_, minlength=8).tolist()},
            "n_tiles": int(len(P))}


def rates(clips, key):
    f = t = 0
    for cd in clips:
        for e in cd["edges"]:
            f += e[key]; t += 4
    return f, t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", default=os.path.expanduser("~/.hermes/cra/videos"))
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--fps", type=float, default=1.0)
    ap.add_argument("--model", default="data/hand_ssl.pt")
    ap.add_argument("--dump", default=None)
    a = ap.parse_args()

    files = sorted(glob.glob(os.path.join(a.clips, "**", "*_web.mp4"), recursive=True))[-a.n:]
    res = analyse(files, a.model, a.fps)
    clips = res["clips"]

    nfr = sum(cd["frames"] for cd in clips)
    print(f"{len(clips)} clips, {nfr} frames, {res['n_tiles']} tiles")

    out = {"n": a.n, "clips": len(clips), "frames": nfr,
           "cluster_sizes": res["cluster_sizes"]}

    print("\n== flip rates ==")
    for name in ("pixels", "matcher", "embed"):
        f, t = rates(clips, name)
        out[name] = {"flips": f, "trans": t, "rate": f / t}
        print(f"{name:7s}: {f}/{t} = {100*f/t:.1f}%")

    # bootstrap over clips
    rng = np.random.default_rng(0)
    diffs = []
    for _ in range(200):
        samp = [clips[i] for i in rng.integers(0, len(clips), len(clips))]
        fm = sum(e["matcher"] for cd in samp for e in cd["edges"])
        fe = sum(e["embed"] for cd in samp for e in cd["edges"])
        tt = sum(4 for cd in samp for e in cd["edges"])
        diffs.append((fm - fe) / tt)
    diffs = np.array(diffs)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    out["bootstrap"] = {"mean": float(diffs.mean()), "lo95": float(lo), "hi95": float(hi),
                        "spans_zero": bool(lo <= 0 <= hi)}
    print(f"\n== bootstrap(matcher-embed), 200 resamples of {len(clips)} clips ==")
    print(f"mean {100*diffs.mean():+.2f}pp  95% [{100*lo:+.2f}, {100*hi:+.2f}]pp  "
          f"{'SPANS ZERO' if lo<=0<=hi else 'excludes zero'}")

    # play / no-play split
    print("\n== flip rate by play presence ==")
    split = {}
    for name in ("pixels", "matcher", "embed"):
        for pl in (True, False):
            f = t = 0
            for cd in clips:
                for e in cd["edges"]:
                    if e["is_play"] == pl:
                        f += e[name]; t += 4
            split[(name, pl)] = (f, t)
    plays = sum(1 for cd in clips for e in cd["edges"] if e["is_play"])
    tot_edges = sum(len(cd["edges"]) for cd in clips)
    out["play_edges"] = plays
    out["edges"] = tot_edges
    print(f"play edges {plays}/{tot_edges} ({100*plays/max(tot_edges,1):.0f}%)")
    for name in ("pixels", "matcher", "embed"):
        fp, tp = split[(name, True)]
        fn, tn = split[(name, False)]
        out[f"{name}_play"] = {"flips": fp, "trans": tp, "rate": fp / max(tp, 1)}
        out[f"{name}_noplay"] = {"flips": fn, "trans": tn, "rate": fn / max(tn, 1)}
        print(f"{name:7s}: at-play {fp}/{tp}={100*fp/max(tp,1):.1f}%   "
              f"away {fn}/{tn}={100*fn/max(tn,1):.1f}%")

    # runtime
    dec = sum(cd["decode_s"] for cd in clips)
    inf = sum(cd["infer_s"] for cd in clips)
    out["runtime"] = {"decode_s": dec, "infer_s": inf, "total_s": dec + inf,
                      "per_clip_s": (dec + inf) / len(clips)}
    print(f"\n== runtime ==")
    print(f"decode {dec:.1f}s + infer {inf:.1f}s = {dec+inf:.1f}s for {len(clips)} clips "
          f"=> {(dec+inf)/len(clips):.2f}s/clip")

    if a.dump:
        with open(a.dump, "w") as fh:
            json.dump(out, fh, indent=2)
        # also dump per-clip for downstream bootstrap
        with open(a.dump.replace(".json", "_perclip.json"), "w") as fh:
            json.dump(clips, fh)
        print("wrote", a.dump)


if __name__ == "__main__":
    main()
