"""Within-cost-group separability: the only confusion that matters.

The cost badge is a validated instrument (LABEL-PLAN sec.2). So the identity decision for a slot is
"which card of THIS cost", i.e. 1-of-1 (Giant), 1-of-2, or 1-of-3. Measure how separable the tied cards
are at hand-tile size, on the shipped art, for lit and greyed.
"""
import itertools, json, sys
import numpy as np
from PIL import Image
sys.path.insert(0, ".")
import cv2
from tools.separable_check import render, feat

COST = {"Goblins": 2, "Spear Goblins": 2, "Archers": 3, "Minions": 3,
        "Fireball": 4, "Mini P.E.K.K.A": 4, "Musketeer": 4, "Giant": 5}
cards = list(COST)

def slug(n): return (n.lower().replace(" ", "-").replace(".", "").replace("é", "e")
                     .replace("p-e-k-k-a", "pekka"))
F, y, st = [], [], []
for i, n in enumerate(cards):
    p = f"data/card_assets_150/{slug(n)}.png"
    for grey in (False, True):
        F.append(feat(render(p, grey=grey))); y.append(i); st.append(grey)
F, y, st = np.stack(F), np.array(y), np.array(st)

def loo_within(mask, label):
    idx = np.where(mask)[0]
    correct = 0
    Fn = F[idx]; yn = y[idx]
    for k in range(len(idx)):
        d = ((Fn - Fn[k]) ** 2).sum(1); d[k] = 9e9
        correct += int(yn[d.argmin()] == yn[k])
    print(f"  {label:26s} n={len(idx):2d} within-group 1-NN {correct}/{len(idx)} = {100*correct/len(idx):.0f}%")

print("within-cost 1-NN on tile-sized renders (cost given):")
for c in sorted(set(COST.values())):
    m = np.array([COST[cards[i]] == c for i in y])
    names = [x for x in cards if COST[x] == c]
    print(f" cost {c}: {names}")
    loo_within(m, f"cost {c}")

print("\npairwise cosine within each cost group (worst of lit/grey):")
sim = F @ F.T
for c in sorted(set(COST.values())):
    names = [cards.index(x) for x in cards if COST[x] == c]
    for a, b in itertools.combinations(names, 2):
        worst = max(sim[2*a, 2*b], sim[2*a+1, 2*b+1], sim[2*a, 2*b+1], sim[2*a+1, 2*b])
        print(f"  {worst:.3f}  {cards[a]} vs {cards[b]}  (both cost {c})")
