"""Name a card tile by matching it against official card art — no vision model, no manual labelling.

The in-game grid and hand show art, not names, so identity used to be inferred from colour histograms against
an old deck screenshot. That silently labelled cards the account does not own. This matches against the real
card images instead:

    assets: RoyaleAPI/cr-api-assets, folder `cards-150` (fetched by `--download`)
    matcher: ORB features + Hamming brute force, count of good matches (distance < 60)

Measured on the live account (10/123 cards): 60-140 good matches for the right card, margin 10-79 over the
runner-up, and the same cards matched identically on two overlapping screenshots.

    python tools/match_cards.py --download            # fetch all 120 card images (once)
    python tools/match_cards.py shots/big/*.jpg       # name each tile
"""
import argparse
import glob
import json
import os
import sys
import urllib.request

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "data", "card_assets_150")
CARDS_JSON = "https://royaleapi.github.io/cr-api-data/json/cards.json"
ASSET_URL = "https://raw.githubusercontent.com/RoyaleAPI/cr-api-assets/master/cards-150/{key}.png"
GOOD = 60          # Hamming distance that counts as a match
ART_TOP = 0.82      # card art occupies the top of the asset; the bottom is frame


def catalogue():
    if not hasattr(catalogue, "_c"):
        catalogue._c = json.loads(urllib.request.urlopen(CARDS_JSON, timeout=30).read())
    return catalogue._c


def download():
    os.makedirs(ASSETS, exist_ok=True)
    ok = 0
    for c in catalogue():
        p = os.path.join(ASSETS, c["key"] + ".png")
        if os.path.exists(p) and os.path.getsize(p) > 800:
            ok += 1
            continue
        try:
            data = urllib.request.urlopen(ASSET_URL.format(key=c["key"]), timeout=20).read()
            with open(p, "wb") as f:
                f.write(data)
            ok += 1
        except Exception:
            pass
    return ok


def descriptors():
    orb = cv2.ORB_create(nfeatures=800)
    out = {}
    for c in catalogue():
        p = os.path.join(ASSETS, c["key"] + ".png")
        if not os.path.exists(p):
            continue
        im = cv2.imread(p, cv2.IMREAD_GRAYSCALE)
        if im is None:
            continue
        h = im.shape[0]
        kp, des = orb.detectAndCompute(im[0:int(h * ART_TOP), :], None)
        if des is not None and len(kp) >= 8:
            out[c["name"]] = des
    return out


def name_tile(path, pool, top=3):
    orb = cv2.ORB_create(nfeatures=800)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    im = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if im is None:
        return []
    kp, des = orb.detectAndCompute(im, None)
    if des is None:
        return []
    scored = []
    for name, ades in pool.items():
        good = sum(1 for m in bf.match(des, ades) if m.distance < GOOD)
        scored.append((good, name))
    scored.sort(reverse=True)
    return scored[:top]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tiles", nargs="*")
    ap.add_argument("--download", action="store_true")
    ap.add_argument("--min-matches", type=int, default=40)
    a = ap.parse_args()
    if a.download:
        n = download()
        print(f"assets ready: {n} of {len(catalogue())} -> {ASSETS}")
        if not a.tiles:
            return 0
    tiles = a.tiles or sorted(glob.glob(os.path.join(ROOT, "shots", "big", "*.jpg")))
    if not tiles:
        raise SystemExit("no tiles: pass paths or capture to shots/big/")
    pool = descriptors()
    print(f"matching {len(tiles)} tiles against {len(pool)} cards\n")
    bad = 0
    for t in tiles:
        sc = name_tile(t, pool)
        if not sc or sc[0][0] < a.min_matches:
            print(f"{os.path.basename(t):26} -- (no confident match)")
            bad += 1
            continue
        good, name = sc[0]
        margin = good - sc[1][0] if len(sc) > 1 else good
        print(f"{os.path.basename(t):26} {name:16} matches={good:3} margin={margin:3}")
    if bad:
        print(f"\n{bad} tile(s) below {a.min_matches} matches — those crops are probably partial cards")
    return 0


if __name__ == "__main__":
    sys.exit(main())
