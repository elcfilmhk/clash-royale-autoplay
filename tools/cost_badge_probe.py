"""Is the elixir-cost badge an independent, readable signal?

The art matcher collapses onto Fireball/Giant because their bright, high-contrast art scores well on almost any
crop. The cost badge is the opposite kind of evidence: a single digit, fixed font, drawn the same way on every
card. If it reads reliably it partitions the deck into cost groups (2: Goblins/Spear Goblins, 3: Archers/Minions,
4: Fireball/Mini P.E.K.K.A/Musketeer, 5: Giant) and the matcher can be constrained to cards of that cost - which
makes "Fireball in 93% of hands" impossible.

This prints, for battle frames, each slot's badge digit as read by Apple Vision OCR, next to the art matcher's
answer. Nothing is changed in the bot; this only measures whether the signal exists.

    python tools/cost_badge_probe.py --max 25
"""
import argparse
import glob
import json
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image

from autoplay import cards, cards_hist
from autoplay.senses import SLOTS, Senses

OCR = os.environ.get("OCR_BIN", "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr")
# Badge sits BOTTOM-CENTRE on the card tile (measured from a 3x zoom of a dumped crop, not guessed: the digit is at
# (210,420) of a 420x468 upscale, i.e. centre-x, cy+62). The first version of this probe looked bottom-LEFT and read
# 0/40 slots.
BADGE = (-20, 46, 20, 78)          # dx0, dy0, dx1, dy1 relative to the slot centre


def ocr_digits(img):
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        img.save(f.name)
        path = f.name
    try:
        out = subprocess.run([OCR, path], capture_output=True, text=True, timeout=60).stdout
        d = json.loads(out) if out.strip() else {"lines": []}
    except Exception:
        return []
    finally:
        os.unlink(path)
    return [(l["text"].strip(), float(l["conf"])) for l in d.get("lines", [])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="/tmp/cra-daily/runs/frames")
    ap.add_argument("--max", type=int, default=25)
    a = ap.parse_args()

    files = sorted(glob.glob(os.path.join(a.frames, "**", "*.jpg"), recursive=True))
    files = files[:: max(1, len(files) // a.max)][: a.max]

    deck_img = Image.open("autoplay/deck1.png").convert("RGB")
    tpl = [cards_hist._template_features(n, deck_img, c, r) for n, _, c, r in cards.DECK]
    names = [n for n, _, _, _ in cards.DECK]
    senses = Senses()
    hits = tot = 0
    for f in files:
        img = np.asarray(Image.open(f).convert("RGB"))
        if img.shape[:2] != (1340, 800):
            continue
        if senses.read(img).get("elixir") is None:
            continue
        line = []
        for i, (cx, cy) in enumerate(SLOTS):
            x0, y0, x1, y1 = cx + BADGE[0], cy + BADGE[1], cx + BADGE[2], cy + BADGE[3]
            badge = Image.fromarray(img[y0:y1, x0:x1]).resize(((x1 - x0) * 3, (y1 - y0) * 3), Image.LANCZOS)
            dig = [t for t, c in ocr_digits(badge) if t.isdigit() and c >= 0.3]
            crop = Image.fromarray(img[cy - 78:cy + 78, cx - 70:cx + 70])
            S = [cards_hist._feature_score(cards_hist._art_features(crop), t) for t in tpl]
            best = names[int(np.argmax(S))]
            line.append(f"s{i + 1} digit={dig[0] if dig else '-':>1} art={best}")
            tot += 1
            hits += 1 if dig else 0
        print(f.split('/')[-2], f[-9:], " | ".join(line))
    print(f"\nbadge digit read on {hits}/{tot} slots")


if __name__ == "__main__":
    main()
