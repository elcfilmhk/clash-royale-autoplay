"""Capture the equipped deck and label it — the one step that keeps card identity honest.

Card identity in `autoplay/cards.py` is built by cropping templates from a screenshot of the deck screen
(`autoplay/deck1.png`), because the deck screen is the only place the eight cards appear at fixed positions. That
means the screenshot goes stale the moment the deck changes in-game, and a stale screenshot silently mislabels
every hand slot.

This tool fixes that in one command: open the deck screen, capture it, and name all eight cards by matching
against official card art (same ORB matcher as `tools/match_cards.py`), then print the result so it can be
compared with the combo in `data/decks.json`.

    python tools/capture_deck.py                 # capture + name, does not overwrite
    python tools/capture_deck.py --write         # also replace autoplay/deck1.png (we no longer are)
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

import uiautomator2 as u2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import match_cards  # noqa: E402

OCR = os.environ.get("OCR_BIN", "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr")
SERIAL = os.environ.get("CRA_SERIAL", "R83W90N98RB")
SHOTS = os.path.join(ROOT, "shots")
LVL = re.compile(r"^\d{1,2}級$")
# deck grid: two rows of four; art centre ~70 px above the level badge
COL_X = [102, 288, 470, 654]
ROW_Y = [430, 720]


def shot(name):
    p = os.path.join(SHOTS, f"{name}.jpg")
    with open(p, "wb") as f:
        subprocess.run(["adb", "-s", SERIAL, "exec-out", "screencap", "-p"], stdout=f)
    return p


def ocr(path):
    out = subprocess.run([OCR, path], capture_output=True, text=True)
    try:
        return json.loads(out.stdout)["lines"]
    except Exception:
        return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="replace autoplay/deck1.png")
    ap.add_argument("--expect", default=None,
                    help="ordered card names for the equipped deck, e.g. "
                         "'Knight,Archers,Minions,Spear Goblins,Fireball,Giant,Mini P.E.K.K.A,Musketeer'. "
                         "ORB mislabels low-margin tiles (measured: Giant read as Giant Skeleton, margin 4), and a "
                         "wrong template mislabels every hand slot for the whole session - so an expected list "
                         "wins over a weak guess.")
    a = ap.parse_args()

    d = u2.connect(SERIAL)
    ls = ocr(shot("state"))
    text = " ".join(t["text"] for t in ls)
    if "關閉" in text:
        for t in ls:
            if "關閉" in t["text"]:
                d.click(int((t["x0"] + t["x1"]) / 2), int((t["y0"] + t["y1"]) / 2))
                time.sleep(1.5)
                break
        ls = ocr(shot("state"))
    if "牌組" not in " ".join(t["text"] for t in ls):
        d.click(240, 1290)
        time.sleep(2.0)

    img_path = shot("deck_now")
    if not match_cards.os.path.isdir(match_cards.ASSETS):
        match_cards.download()

    im = Image.open(img_path).convert("RGB")
    pool = None
    names = []
    for row in ROW_Y:
        for x in COL_X:
            box = (x - 85, row - 150, x + 85, row + 60)
            p = os.path.join(SHOTS, f"decktile_{x}_{row}.jpg")
            im.crop(box).save(p, quality=92)
            if pool is None:
                pool = match_cards.descriptors()
            sc = match_cards.name_tile(p, pool, top=2)
            name = sc[0][1] if sc and sc[0][0] >= 40 else None
            names.append(name)
            print(f"  slot {len(names)-1} ({x},{row}) -> {name}"
                  + (f"  matches={sc[0][0]} margin={sc[0][0]-sc[1][0]}" if sc and len(sc) > 1 else ""))
    if a.expect:
        want = [c.strip() for c in a.expect.split(",")]
        if len(want) != len(names):
            print(f"\n[expect] {len(want)} cards given but {len(names)} slots found - ignoring the override")
        else:
            fixed = []
            for i, (got, exp) in enumerate(zip(names, want)):
                if got != exp:
                    print(f"  [expect] slot {i}: ORB said {got!r}, using {exp!r}")
                    got = exp
                fixed.append(got)
            names = fixed
    print("\ncaptured deck:", names)

    levels = [t["text"] for t in ocr(img_path) if LVL.match(t["text"].strip())]
    print("level badges on screen:", levels)

    try:
        lib = json.load(open(os.path.join(ROOT, "data", "decks.json")))["decks"]
        for key, deck in lib.items():
            cards = deck["cards"] if isinstance(deck, dict) else deck
            title = deck.get("title", key) if isinstance(deck, dict) else key
            if sorted(cards) == sorted([n for n in names if n]):
                print(f"matches saved combo: {key} ({title})")
                break
        else:
            print("does not match any saved combo — add it to data/decks.json if it is a keeper")
    except Exception as e:
        print("could not compare with data/decks.json:", e)

    if a.write:
        Image.open(img_path).save(os.path.join(ROOT, "autoplay", "deck1.png"))
        print("wrote autoplay/deck1.png — card templates will now match this deck")
    return 0


if __name__ == "__main__":
    sys.exit(main())
