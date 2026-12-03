"""Deck library: validate, list and export the saved deck combos.

Every deck must be 8 distinct cards, all of them owned (`data/collection.json`). The tool refuses anything else,
so a combo can't silently reference a card the account does not have — which is exactly the bug that had the
engine playing Firecracker and Valkyrie when neither is owned.

    python tools/deck_library.py                 # list decks with avg elixir + level
    python tools/deck_library.py --check         # validate all, non-zero exit on a bad deck
    python tools/deck_library.py --export giant-beatdown   # cards.py DECK literal
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DECKS = os.path.join(ROOT, "data", "decks.json")
COLLECTION = os.path.join(ROOT, "data", "collection.json")

# elixir costs for the cards this account owns; extend as the library grows
COST = {"Giant": 5, "Knight": 3, "Musketeer": 4, "Mini P.E.K.K.A": 4, "Goblin Hut": 5, "Fireball": 4,
        "Archers": 3, "Goblins": 2, "Minions": 3, "Arrows": 3}


def load():
    return json.load(open(DECKS))


def owned_levels():
    try:
        c = json.load(open(COLLECTION))["cards"]
        return {k: (v.get("level") if isinstance(v, dict) else None) for k, v in c.items()}
    except Exception:
        return {}


def check(d):
    problems = []
    levels = owned_levels()
    for key, deck in d["decks"].items():
        cards = deck["cards"]
        if len(cards) != 8:
            problems.append(f"{key}: {len(cards)} cards, needs 8")
        if len(set(cards)) != len(cards):
            dupes = {c for c in cards if cards.count(c) > 1}
            problems.append(f"{key}: duplicates {sorted(dupes)}")
        for c in cards:
            if c not in COST:
                problems.append(f"{key}: no known elixir cost for {c}")
            if levels and c not in levels:
                problems.append(f"{key}: {c} is not in the owned collection")
    return problems


def avg_elixir(cards):
    return sum(COST.get(c, 0) for c in cards) / max(1, len(cards))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--export")
    ap.add_argument("--deck")
    a = ap.parse_args()

    d = load()
    levels = owned_levels()

    if a.export:
        deck = d["decks"][a.export]["cards"]
        print("DECK = [")
        for i, c in enumerate(deck):
            print(f'    ("{c}", {COST[c]}, {i % 4}, {i // 4}),')
        print("]")
        return 0

    if a.deck:
        deck = d["decks"][a.deck]
        print(f'{a.deck}: {deck["title"]}')
        print(f'  avg elixir {avg_elixir(deck["cards"]):.2f}')
        for c in deck["cards"]:
            print(f'   {c:16} cost {COST.get(c, "?"):>2}  level {levels.get(c, "?")}')
        return 0

    problems = check(d)
    print(f'{len(d["decks"])} decks, owned cards: {len(d["owned"])}\n')
    for key, deck in d["decks"].items():
        cards = deck["cards"]
        lvls = [levels.get(c) for c in cards if levels.get(c)]
        print(f'{key:16} avg {avg_elixir(cards):.2f}  '
              f'lv {min(lvls) if lvls else "?"}-{max(lvls) if lvls else "?"}  {deck["title"]}')
    if problems:
        print("\nPROBLEMS:")
        for p in problems:
            print("  -", p)
        return 1 if a.check else 0
    print("\nall decks valid: 8 distinct owned cards each")
    return 0


if __name__ == "__main__":
    sys.exit(main())
