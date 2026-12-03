"""Turn `shots/cards/*.jpg` into a labelled card index.

`read_collection.py` already gets the numbers off the grid (Apple Vision OCR reads `1級` and `25/4`). What it
cannot do is name the card, because the grid draws art rather than text. This tool makes that a single pass:

    python tools/label_cards.py montage          # one contact sheet, numbered, to look at
    python tools/label_cards.py apply names.json # {"0": "Knight", "1": "Firecracker", ...}
    python tools/label_cards.py status

`names.json` is merged into `data/card_labels.json`, and `read_collection.py --write` then produces
`data/collection.json` with real names next to real levels.
"""
import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CARDS = os.path.join(ROOT, "shots", "cards")
LABELS = os.path.join(ROOT, "data", "card_labels.json")
SHEET = os.path.join(ROOT, "shots", "cards_sheet.jpg")


def tiles(prefix=None):
    """Card crops, newest capture only unless `prefix` is given.

    Two capture sessions (the aborted first attempt and today's) leave the same card on disk twice, which is
    what made the first contact sheet look duplicated.
    """
    out = sorted(glob.glob(os.path.join(CARDS, "*.jpg")))
    if prefix:
        out = [p for p in out if os.path.basename(p).startswith(prefix)]
    return out


def dedupe(paths, tol=35.0):
    """Drop crops that are the same picture (32x32 grey mean-abs-diff below `tol`)."""
    import numpy as np
    from PIL import Image
    kept, sigs = [], []
    for p in paths:
        v = np.asarray(Image.open(p).convert("L").resize((32, 32)), dtype=np.float32)
        if any(np.abs(v - k).mean() < tol for k in sigs):
            continue
        kept.append(p)
        sigs.append(v)
    return kept


def montage(cols=5, tile=150, pad=8, label=True):
    from PIL import Image, ImageDraw
    paths = dedupe(tiles(os.environ.get("CARD_PREFIX")), float(os.environ.get("CARD_DEDUPE_TOL", "35")))
    if not paths:
        raise SystemExit("no tiles in shots/cards/ — run tools/read_collection.py first")
    rows = (len(paths) + cols - 1) // cols
    W = cols * (tile + pad) + pad
    H = rows * (tile + pad + (14 if label else 0)) + pad
    sheet = Image.new("RGB", (W, H), (18, 18, 22))
    dr = ImageDraw.Draw(sheet)
    for i, p in enumerate(paths):
        r, c = divmod(i, cols)
        x = pad + c * (tile + pad)
        y = pad + r * (tile + pad + (14 if label else 0))
        im = Image.open(p).convert("RGB").resize((tile, tile))
        sheet.paste(im, (x, y))
        if label:
            dr.text((x + 2, y + tile + 1), f"{i}: {os.path.basename(p)[:18]}", fill=(230, 230, 230))
    sheet.save(SHEET, quality=88)
    return SHEET, len(paths)


def apply(names_path):
    names = json.load(open(names_path))
    cur = json.load(open(LABELS)) if os.path.exists(LABELS) else {}
    paths = tiles()
    added = 0
    for k, v in names.items():
        i = int(k)
        if i >= len(paths):
            print(f"  skip {k}: only {len(paths)} tiles")
            continue
        cur[os.path.basename(paths[i])] = v
        added += 1
    json.dump(cur, open(LABELS, "w"), indent=1, ensure_ascii=False)
    print(f"labelled {added} tiles -> {LABELS} ({len(cur)} total)")


def status():
    cur = json.load(open(LABELS)) if os.path.exists(LABELS) else {}
    paths = tiles()
    done = sum(1 for p in paths if os.path.basename(p) in cur)
    print(f"tiles {len(paths)} | labelled {done} | unlabelled {len(paths)-done}")
    for p in paths:
        b = os.path.basename(p)
        print(f"  {b:28} {cur.get(b, '-')}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["montage", "apply", "status"])
    ap.add_argument("arg", nargs="?")
    a = ap.parse_args()
    if a.cmd == "montage":
        p, n = montage()
        print(f"{n} tiles -> {p}")
    elif a.cmd == "apply":
        if not a.arg:
            raise SystemExit("apply needs a names.json path")
        apply(a.arg)
    else:
        status()


if __name__ == "__main__":
    main()
