"""Read the Collection screen into `data/collection.json`.

What works without training anything:
  * **Apple Vision OCR** (`vision_ocr`, the same binary the bot navigates with) reads the level badges
    ("1級", "3級") and copy counters ("25/4", "6/2") reliably on the card grid.
  * **Template matching** on the card art identifies the cards we already hold templates for
    (`cards_hist`/`deck1.png` — the 8 in the deck).

What does not: naming the other cards from text, because the grid shows art, not names. The tool therefore
crops every card tile to `shots/cards/` as well, so labelling is a one-time pass (the same shape as the unit
detector: label once, then it is automatic).

    python tools/read_collection.py                    # use the live screen
    python tools/read_collection.py --image shots/x.jpg
    python tools/read_collection.py --image ... --write  # merge into data/collection.json
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OCR = os.environ.get("OCR_BIN", "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr")
SERIAL = os.environ.get("CRA_SERIAL", "R83W90N98RB")
SHOTS = os.path.join(ROOT, "shots")
LEVEL_RE = re.compile(r"^(\d{1,2})\s*級$")
COUNT_RE = re.compile(r"^(\d{1,3})\s*/\s*(\d{1,3})$")


def snap(path):
    with open(path, "wb") as f:
        subprocess.run(["adb", "-s", SERIAL, "exec-out", "screencap", "-p"], stdout=f)
    return path


def ocr(path):
    out = subprocess.run([OCR, path], capture_output=True, text=True)
    try:
        return json.loads(out.stdout)["lines"]
    except Exception:
        return []


def cells(lines):
    """Pair every level badge with its copy counter and the card tile above it."""
    levels = [l for l in lines if LEVEL_RE.match(l["text"].strip())]
    counts = [l for l in lines if COUNT_RE.match(l["text"].strip())]
    out = []
    for lv in levels:
        lvl = int(LEVEL_RE.match(lv["text"].strip()).group(1))
        cx = (lv["x0"] + lv["x1"]) / 2
        below = [c for c in counts if c["y0"] > lv["y1"] - 4 and abs((c["x0"] + c["x1"]) / 2 - cx) < 90]
        cnt = None
        if below:
            c = min(below, key=lambda c: c["y0"])
            m = COUNT_RE.match(c["text"].strip())
            cnt = [int(m.group(1)), int(m.group(2))]
        out.append(dict(x=int(cx), y=int(lv["y0"]), level=lvl, copies=cnt))
    return sorted(out, key=lambda c: (c["y"] // 100, c["x"]))


def crop_tiles(img_path, found, prefix):
    """Save the tile above each level badge so cards can be labelled once."""
    from PIL import Image
    os.makedirs(os.path.join(SHOTS, "cards"), exist_ok=True)
    im = Image.open(img_path)
    saved = []
    for i, c in enumerate(found):
        y0 = max(0, c["y"] - 120)
        y1 = min(im.height, c["y"] - 6)
        if y1 - y0 < 12:                       # badge sits at the very top of the screen: nothing to crop
            continue
        box = (max(0, c["x"] - 52), y0, min(im.width, c["x"] + 52), y1)
        p = os.path.join(SHOTS, "cards", f"{prefix}_{i:02d}_lv{c['level']}.jpg")
        im.crop(box).convert("RGB").save(p, quality=90)
        saved.append(p)
    return saved


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--prefix", default="coll")
    a = ap.parse_args()

    path = a.image or snap(os.path.join(SHOTS, "collection.jpg"))
    lines = ocr(path)
    found = cells(lines)
    if not found:
        print(f"no level badges found in {path} — is the Collection screen open?")
        print("tokens:", [l["text"] for l in lines][:20])
        return 1

    tiles = crop_tiles(path, found, a.prefix)
    print(f"{len(found)} cards on screen (levels from Apple Vision OCR):")
    for c, t in zip(found, tiles):
        print(f"  ({c['x']:3},{c['y']:4}) level {c['level']:2} copies {c['copies']}  tile {os.path.basename(t)}")

    out = dict(source=os.path.basename(path), cards=found, tiles=[os.path.basename(t) for t in tiles])
    p = os.path.join(SHOTS, "collection_read.json")
    json.dump(out, open(p, "w"), indent=1)
    print(f"\nwrote {p}")

    if a.write:
        cp = os.path.join(ROOT, "data", "collection.json")
        cur = json.load(open(cp)) if os.path.exists(cp) else {"cards": {}}
        for c in found:
            cur["cards"].setdefault(f"unknown_{c['x']}x{c['y']}", {})
            cur["cards"][f"unknown_{c['x']}x{c['y']}"] = dict(level=c["level"], copies=c["copies"])
        json.dump(cur, open(cp, "w"), indent=1)
        print(f"merged {len(found)} entries into {cp} (names to be filled from the crops)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
