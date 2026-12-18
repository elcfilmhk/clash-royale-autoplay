"""Card identity by art template matching.

Deck screen (deck1.png, 800x1340) gives the ground truth: 8 cards in a 2x4 grid,
badge digits OCRed at x=61/244/425/609, y=362 (row1) and 656 (row2) ->
row1 costs 3,3,3,3 = Knight, Firecracker, Minions, Arrows
row2 costs 4,5,4,4 = Fireball, Giant, Mini P.E.K.K.A, Valkyrie
Card art centres: x = 124, 308, 490, 672 ; y = 375 (row1), 670 (row2)

Hand in battle: 4 slots at x = 273, 432, 591, 750, art centre y ~= 1210.
"""
import json
import numpy as np
from PIL import Image

import os

COST = {"Giant": 5, "Knight": 3, "Musketeer": 4, "Mini P.E.K.K.A": 4, "Goblin Hut": 5, "Fireball": 4,
        "Archers": 3, "Goblins": 2, "Spear Goblins": 2, "Minions": 3, "Arrows": 3, "Cannon": 3,
        "Valkyrie": 4, "Battle Ram": 4}
# Elixir costs for the full 120-card asset set, used by the open-vocabulary (random-deck campaign) matcher.
# The fixed-deck entry above stays intact; this only adds the cards that were never in data/decks.json.
COST.update({
    "Archer Queen": 5, "Baby Dragon": 4, "Balloon": 5, "Bandit": 3, "Barbarian Barrel": 2,
    "Barbarian Hut": 7, "Barbarians": 5, "Bats": 2, "Battle Healer": 3, "Bomb Tower": 4, "Bomber": 3,
    "Bowler": 5, "Cannon Cart": 5, "Clone": 3, "Dark Prince": 4, "Dart Goblin": 3, "Earthquake": 3,
    "Electro Dragon": 5, "Electro Giant": 6, "Electro Spirit": 1, "Electro Wizard": 4,
    "Elite Barbarians": 6, "Elixir Collector": 6, "Elixir Golem": 3, "Executioner": 5, "Fire Spirit": 1,
    "Firecracker": 3, "Fisherman": 3, "Flying Machine": 4, "Freeze": 4, "Furnace": 4,
    "Giant Skeleton": 6, "Giant Snowball": 2, "Goblin Barrel": 2, "Goblin Cage": 4, "Goblin Drill": 4,
    "Goblin Gang": 3, "Goblin Giant": 6, "Golden Knight": 4, "Golem": 8, "Graveyard": 5, "Guards": 3,
    "Heal Spirit": 1, "Hog Rider": 4, "Hunter": 4, "Ice Golem": 2, "Ice Spirit": 1, "Ice Wizard": 3,
    "Inferno Dragon": 4, "Inferno Tower": 5, "Lava Hound": 7, "Lightning": 6, "Lumberjack": 4,
    "Magic Archer": 4, "Mega Knight": 7, "Mega Minion": 3, "Mighty Miner": 3, "Miner": 3,
    "Minion Horde": 5, "Mirror": 1, "Monk": 5, "Mortar": 4, "Mother Witch": 4, "Night Witch": 4,
    "P.E.K.K.A": 7, "Party Hut": 5, "Party Rocket": 6, "Phoenix": 4, "Poison": 4, "Prince": 5,
    "Princess": 3, "Rage": 2, "Raging Prince": 6, "Ram Rider": 5, "Rascals": 5, "Rocket": 6,
    "Royal Delivery": 3, "Royal Ghost": 3, "Royal Giant": 6, "Royal Hogs": 5, "Royal Recruits": 7,
    "Santa Hog Rider": 5, "Skeleton Army": 3, "Skeleton Barrel": 2, "Skeleton Dragons": 4,
    "Skeleton King": 4, "Skeletons": 1, "Sparky": 6, "Super Archers": 3, "Super Ice Golem": 2,
    "Super Lava Hound": 3, "Super Magic Archer": 4, "Super Mini P.E.K.K.A": 4, "Super Witch": 5,
    "Tesla": 4, "The Log": 2, "Three Musketeers": 9, "Tombstone": 3, "Tornado": 3,
    "Terry": 3,  # asset exists; cost not verified against a card panel, 3 is a placeholder (never 0)
    "Wall Breakers": 2, "Witch": 5, "Wizard": 5, "X-Bow": 6, "Zap": 2, "Zappies": 4,
})
# A missing cost here does NOT fail loudly - load_deck() falls back to a hardcoded 8-card list where every cost
# is 3, and the bot then plays with wrong costs and wrong names. Measured consequence: an entire session ran on
# the fallback deck ("Goblins" instead of "Spear Goblins", every card cost 3), which produced 21 failed deploys
# in one block. Any new deck card MUST be added here.
DECKS_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "decks.json")


def load_deck(name=None):
    """Deck combo from data/decks.json -> [(name, cost, col, row)].

    IMPORTANT: (col, row) describes where the card sits on the in-game deck screen, because the templates are
    cropped from that screenshot (deck1.png). The bot cannot verify what deck is set in the game, so the combo
    named here must actually be the one equipped — otherwise the histogram identity names the wrong cards.
    """
    name = name or os.environ.get("CRA_DECK") or "current-ladder"
    try:
        import json
        d = json.load(open(DECKS_JSON))
        # decks.json stores a combo as a LIST of names; an older shape used {"cards": [...]}. Reading only the
        # dict form raised KeyError on every deck this project actually ships, so load_deck() silently returned
        # the hardcoded fallback (names "Goblins"/"Arrows", every cost 3) and the bot played a deck it was not
        # using. That is where the "Goblins" deploys that spent nothing came from.
        _v = d["decks"][name]
        cards = _v["cards"] if isinstance(_v, dict) else _v
        return [(c, COST[c], i % 4, i // 4) for i, c in enumerate(cards)], name
    except Exception:
        return [(c, 3, i % 4, i // 4) for i, c in enumerate(
            ["Knight", "Archers", "Goblins", "Minions", "Arrows", "Giant", "Musketeer", "Fireball"])], "fallback"


DECK, DECK_NAME = load_deck()
COL_X = [124, 308, 490, 672]
ROW_Y = [375, 670]
HALF_W, HALF_H = 66, 78
N = 32                      # normalised template size


def crop_norm(img, cx, cy):
    box = (cx - HALF_W, cy - HALF_H, cx + HALF_W, cy + HALF_H)
    c = img.crop(box).convert("L").resize((N, N), Image.LANCZOS)
    a = np.asarray(c).astype(float)
    a -= a.mean()
    s = a.std()
    return a / s if s > 1e-6 else a


def build(deck_png, out_json):
    img = Image.open(deck_png)
    tpl = []
    for name, cost, col, row in DECK:
        v = crop_norm(img, COL_X[col], ROW_Y[row])
        tpl.append({"name": name, "cost": cost, "vec": np.round(v, 4).tolist()})
    with open(out_json, "w") as f:
        json.dump(tpl, f)
    print("templates:", [(t["name"], t["cost"]) for t in tpl])
    return tpl


def load(out_json):
    with open(out_json) as f:
        raw = json.load(f)
    return [(t["name"], t["cost"], np.array(t["vec"])) for t in raw]


def identify(img, templates, slots, cy, verbose=False):
    """Return [(name,cost,score,margin)] for each hand slot."""
    out = []
    for sx in slots:
        v = crop_norm(img, sx, cy)
        scored = sorted(((float((v * t[2]).mean()), t[0], t[1]) for t in templates), reverse=True)
        best, second = scored[0], scored[1]
        out.append((best[1], best[2], round(best[0], 3), round(best[0] - second[0], 3)))
        if verbose:
            print(f"   slot x={sx}: {best[1]:<16} cost={best[2]} score={best[0]:.3f} "
                  f"margin={best[0]-second[0]:+.3f} (2nd {second[1]})")
    return out


if __name__ == "__main__":
    import sys
    build("/Volumes/Mac_extended2/study/gesture/deck1.png",
          "/Volumes/Mac_extended2/study/gesture/templates.json")
    tpl = load("/Volumes/Mac_extended2/study/gesture/templates.json")

    # validate on the deck screen itself (should be a perfect match)
    deck_img = Image.open("/Volumes/Mac_extended2/study/gesture/deck1.png")
    print("\nself-check on deck screen:")
    identify(deck_img, tpl, [COL_X[c] for c in range(4)], ROW_Y[0], verbose=True)
    identify(deck_img, tpl, [COL_X[c] for c in range(4)], ROW_Y[1], verbose=True)

    test = sys.argv[1] if len(sys.argv) > 1 else "/Volumes/Mac_extended2/study/gesture/last_try.png"
    print(f"\nhand read from {test}:")
    identify(Image.open(test), tpl, [273, 432, 591, 750], 1210, verbose=True)
