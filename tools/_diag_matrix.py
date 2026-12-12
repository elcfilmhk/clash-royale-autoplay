"""Print the 4x8 score matrix for a few battle frames - a look at WHY the decoder picks what it picks."""
import glob

import numpy as np
from PIL import Image

from autoplay import cards, cards_hist
from autoplay.senses import SLOTS, Senses

files = sorted(glob.glob("/tmp/cra-daily/runs/frames/**/*.jpg", recursive=True))[:40]
deck_img = Image.open("autoplay/deck1.png").convert("RGB")
tpl = [cards_hist._template_features(n, deck_img, c, r) for n, _, c, r in cards.DECK]
names = [n for n, _, _, _ in cards.DECK]
s = Senses()
shown = 0
for f in files:
    img = np.asarray(Image.open(f).convert("RGB"))
    if img.shape[:2] != (1340, 800):
        continue
    if s.read(img).get("elixir") is None:
        continue
    crops = [Image.fromarray(img[cy - 78:cy + 78, cx - 70:cx + 70]) for cx, cy in SLOTS]
    S = np.array([[cards_hist._feature_score(cards_hist._art_features(c), t) for t in tpl] for c in crops])
    print(f.split("/")[-2], f[-9:])
    for i, row in enumerate(S):
        order = np.argsort(row)[::-1][:3]
        print("  slot", i + 1, " | ".join(f"{names[j]}={row[j]:.2f}" for j in order))
    shown += 1
    if shown >= 3:
        break
