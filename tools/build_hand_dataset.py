"""Build a labelled hand-tile dataset from a dumped block — labels come from the bot's own plays.

Why this can work without anyone labelling cards: when the bot plays card C at t, the hand changes in exactly one
place, and the tile that changed is C. Frames on either side of t are in the dump with timestamps, so the slot can be
found by differencing rather than guessed:

    before = frame closest to t-2s      after = frame closest to t+3s
    slot   = argmax |before_tile - after_tile|      (the card that left the hand)
    label  = the card the log says was played at t

Acceptance filter: the event is only used if the log shows a confirmed play (a spend), because a retried or
unaffordable tap changes nothing and would label a tile that never moved.

Output: data/hand_labels/<Card>/NNNNN.jpg + data/hand_labels/index.csv

    python tools/build_hand_dataset.py --frames /tmp/cra-daily/runs/frames --log ~/.hermes/cra/daily/2026-12-13.out
"""
import argparse
import csv
import glob
import json
import os
import re

import numpy as np
from PIL import Image

SLOTS = [(256, 1190), (396, 1190), (540, 1190), (676, 1190)]
BADGE = (-20, 46, 20, 78)
HW, TOP, BOT = 60, 62, 34          # art-only window, so the border and badge do not dominate the difference

DECISION = re.compile(r"t=\s*([0-9.]+)s .*?-> ([A-Za-z .]+?) \((\d+)\) @.*?elixir_before=([0-9.]+)")
TAIL = re.compile(r"(elixir_before=[0-9.]+|elixir [0-9.]+)")


def frames_with_t(root):
    out = []
    for man in glob.glob(os.path.join(root, "**", "manifest.jsonl"), recursive=True):
        rows = {}
        for line in open(man):
            d = json.loads(line)
            rows[d["f"]] = d["t"]
        for f, t in rows.items():
            out.append((t, os.path.join(os.path.dirname(man), f)))
    out.sort()
    return out


def badge_cost(img, i, centers, costs):
    """Cost of the card in slot i, from the labelled badge model. Independent of the art matcher."""
    cx, cy = SLOTS[i]
    a = np.asarray(Image.fromarray(img[cy + BADGE[1]:cy + BADGE[3], cx + BADGE[0]:cx + BADGE[2]]).convert("RGB"),
                   dtype=np.int16)
    lum = a.max(axis=2)
    thr = max(90, 0.72 * float(np.percentile(lum, 97)))
    white = lum > thr
    if white.sum() < 6:
        return None
    ys, xs = np.where(white)
    crop = Image.fromarray((white[ys.min():ys.max() + 1, xs.min():xs.max() + 1] * 255).astype(np.uint8))
    v = (np.asarray(crop.resize((20, 20), Image.LANCZOS), dtype=np.float32) / 255.0).ravel()
    return int(costs[int(np.argmin(((centers - v) ** 2).sum(axis=1)))])


def tile(img, i):
    cx, cy = SLOTS[i]
    return np.asarray(Image.fromarray(img[cy - TOP:cy + BOT, cx - HW:cx + HW]).convert("L").resize((32, 32)),
                      dtype=np.float32) / 255.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="/tmp/cra-daily/runs/frames")
    ap.add_argument("--log", default=os.path.expanduser("~/.hermes/cra/daily/2026-12-13.out"))
    ap.add_argument("--out", default="data/hand_labels")
    ap.add_argument("--before", type=float, default=2.0)
    ap.add_argument("--after", type=float, default=3.0)
    a = ap.parse_args()

    fr = frames_with_t(a.frames)
    if not fr:
        raise SystemExit("no manifest frames - run a block with CRA_DUMP=1 first")
    print(f"{len(fr)} frames across {len({os.path.dirname(p) for _, p in fr})} matches")

    # Success is NOT logged: only failures print "[deploy] ... no spend". The reliable signal is the next decision's
    # elixir_before - a drop means elixir was actually spent, so the card really left the hand.
    events = []
    for line in open(a.log, errors="replace"):
        m = DECISION.search(line)
        if m:
            events.append([float(m.group(1)), m.group(2).strip(), int(m.group(3)), float(m.group(4))])
    confirmed = []
    for cur, nxt in zip(events, events[1:]):
        spent = cur[3] - nxt[3]
        if spent > 0.5:                      # regen is ~0.36 elixir/s, so any drop is a real spend
            confirmed.append(tuple(cur))
    print(f"{len(events)} decisions, {len(confirmed)} with an elixir drop confirming the play")

    # Start clean: previous runs wrote into the same tree, so stale tiles silently joined later datasets and
    # inflated counts (815 files for a 152-tile build).
    import shutil
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out, exist_ok=True)
    cache = {}

    def load(path):
        if path not in cache:
            if len(cache) > 60:
                cache.clear()
            cache[path] = np.asarray(Image.open(path).convert("RGB"))
        return cache[path]

    z = np.load("data/badge_costs.npz")
    centers, costs = z["centers"], z["cost_by_cluster"]
    rows, n = [], 0
    for t, card, cost, _ in confirmed:
        before = [f for f in fr if abs(f[0] - (t - a.before)) <= 1.2]
        after = [f for f in fr if abs(f[0] - (t + a.after)) <= 1.2]
        if not before or not after:
            continue
        b, a2 = load(before[-1][1]), load(after[-1][1])
        diffs = [float(np.abs(tile(b, i) - tile(a2, i)).mean()) for i in range(4)]
        slot = int(np.argmax(diffs))
        # A play changes TWO tiles (the card leaves, the next slides in). Disambiguate with the COST BADGE, which is
        # an independent, labelled signal: the slot that changed must hold a card of the played card's cost. Keep the
        # play only if exactly one changed slot matches that cost.
        changed = [i for i in range(4) if diffs[i] >= 0.04]
        cand = [i for i in changed if badge_cost(b, i, centers, costs) == cost]
        if len(cand) != 1:
            continue
        slot = cand[0]
        # The hand is stable between plays, so every frame since the previous play shows the SAME card in that slot.
        # Labelling only the two frames around the play wastes the 5-10 frames that carry the same label.
        prev_t = [e[0] for e in confirmed if e[0] < t - 1]
        win_start = max(prev_t) + 1.0 if prev_t else 0.5
        window = [f for f in fr if win_start <= f[0] <= t - 0.5]
        d = os.path.join(a.out, card.replace(" ", "_").replace(".", ""))
        os.makedirs(d, exist_ok=True)
        cx, cy = SLOTS[slot]
        clip = os.path.basename(os.path.dirname(before[-1][1]))
        for ft, fpath in window:
            try:
                im = load(fpath)
            except Exception:
                continue
            p = os.path.join(d, f"{n:05d}.jpg")
            Image.fromarray(im[cy - TOP:cy + BOT, cx - HW:cx + HW]).save(p, quality=80)
            rows.append({"path": p, "card": card, "cost": cost, "slot": slot, "t": round(ft, 1),
                         "diff": round(diffs[slot], 3), "clip": clip})
            n += 1

    with open(os.path.join(a.out, "index.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["path", "card", "cost", "slot", "t", "diff", "clip"])
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    print(f"{n} labelled tiles -> {a.out}")
    for k, v in Counter(r["card"] for r in rows).most_common():
        print(f"  {k:<16} {v}")


if __name__ == "__main__":
    main()
