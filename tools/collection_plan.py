"""Collection planner: what to unlock, request and upgrade, so the account can field a meta deck.

Inputs
  * `data/meta_decks.json`  — 358 meta decks of Nov 2026 (RoyaleFish's `league_decks_web.json`,
    cards + form flags + a weight `w`). Refresh with `--refresh`.
  * `data/collection.json`  — what the account owns. Seed by hand or from OCR later; missing cards are
    simply not in the file.

Output: the closest meta decks, the exact cards we are missing, and a request/upgrade order grounded in
Supercell's own numbers (clashdeckster, Nov 2026):
  request window    every 7 h, Common/Rare only, and requests CANNOT unlock a new card
  level cap         16; last step (15->16) = 120,000 gold for every rarity
  to max a card     Common 365,625g/23,086 copies · Rare 365,600g/4,786 · Epic 364,400g/596
                    Legendary 355,000g/67 · Champion 335,000g/41
  a full 8-card deck from scratch to 16 costs about 2.9 M gold

    python tools/collection_plan.py
    python tools/collection_plan.py --refresh      # re-download the meta list
"""
import argparse
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
META_URL = ("https://raw.githubusercontent.com/fabiospalla9-tech/RoyaleFish/main/"
            "training/league_decks_web.json")

GOLD_TO_MAX = {"Common": 365625, "Rare": 365600, "Epic": 364400, "Legendary": 355000, "Champion": 335000}
COPIES_TO_MAX = {"Common": 23086, "Rare": 4786, "Epic": 596, "Legendary": 67, "Champion": 41}
RARITY_START = {"Common": 1, "Rare": 3, "Epic": 6, "Legendary": 9, "Champion": 11}
REQUESTABLE = {"Common", "Rare"}


def refresh_meta():
    os.makedirs(DATA, exist_ok=True)
    with urllib.request.urlopen(META_URL, timeout=60) as r:
        raw = r.read().decode()
    json.loads(raw)                                   # validate before writing
    with open(os.path.join(DATA, "meta_decks.json"), "w") as f:
        f.write(raw)
    return len(json.loads(raw))


def load_meta():
    p = os.path.join(DATA, "meta_decks.json")
    if not os.path.exists(p):
        refresh_meta()
    return json.load(open(p))


def load_collection():
    p = os.path.join(DATA, "collection.json")
    if not os.path.exists(p):
        return {"cards": {}, "note": "seed data/collection.json with the cards the account owns"}
    return json.load(open(p))


RARITY = {}


def rarity_map():
    """Card -> rarity, from the simulator's catalogue where possible (it carries the rarity column)."""
    global RARITY
    if RARITY:
        return RARITY
    try:
        sys.path.insert(0, os.path.join(ROOT, "simlab"))
        import sim as S
        rows = S.catalogue()
        for r in rows:
            name = r[0]
            rarity_code = r[3] if len(r) > 3 else None
            RARITY[name] = {0: "Common", 1: "Rare", 2: "Epic", 3: "Legendary", 4: "Champion"}.get(
                rarity_code, "?")
    except Exception:
        RARITY = {}
    return RARITY


def deck_distance(deck_cards, owned):
    return [c for c in deck_cards if c not in owned]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--top", type=int, default=5)
    a = ap.parse_args()

    if a.refresh:
        print(f"refreshed meta list: {refresh_meta()} decks")
    meta = load_meta()
    col = load_collection()
    owned = set(col.get("cards", {}).keys())
    levels = col.get("cards", {})

    ranked = []
    for d in meta:
        cards = d["d"]
        missing = deck_distance(cards, owned)
        ranked.append((len(missing), -float(d.get("w", 0)), cards, missing, d.get("f")))
    ranked.sort()

    print(f"collection: {len(owned)} cards owned — {', '.join(sorted(owned)) or 'none recorded'}")
    print(f"meta decks: {len(meta)}\n")
    print("closest meta decks to this collection:")
    for n, negw, cards, missing, forms in ranked[:a.top]:
        print(f"  {n} missing (weight {-negw:.1f}): {', '.join(cards)}")
        if missing:
            print(f"      missing: {', '.join(missing)}")

    # which missing cards unlock the most meta decks
    freq = {}
    for n, negw, cards, missing, forms in ranked:
        for c in missing:
            freq[c] = freq.get(c, 0) + (1 if n <= 3 else 0.2)
    print("\ncards worth unlocking first (appear in the decks we are closest to):")
    for c, score in sorted(freq.items(), key=lambda kv: -kv[1])[:12]:
        r = rarity_map().get(c, "?")
        note = "requestable" if r in REQUESTABLE else "chests/shop only"
        print(f"  {c:18} {r:10} score {score:5.1f}  {note}")

    # upgrade order for a deck once complete
    best = ranked[0]
    print(f"\nif we complete the closest deck ({best[0]} missing), upgrade order:")
    print("  1. the win condition first (its level decides whether a push reaches the tower)")
    print("  2. spells next (damage scales with level; they carry between decks)")
    print("  3. cards shared by several meta decks")
    print(f"  gold to take an 8-card deck from scratch to 16: about "
          f"{sum(GOLD_TO_MAX['Common'] for _ in range(8)):,} for all-common,")
    print("  ~2.9 M for a mixed deck (Supercell's own table).")
    print("\nrequest windows: every 7 h, Common/Rare only, and a request cannot unlock a new card —")
    print("unlocking has to come from chests, shop or rewards first.")

    out = os.path.join(DATA, "collection_plan.json")
    with open(out, "w") as f:
        json.dump(dict(owned=sorted(owned), ranked=[dict(missing=k, cards=c, weight=-w)
                                                    for k, w, c, m, f in ranked[:20]],
                       unlock_priority=sorted(freq.items(), key=lambda kv: -kv[1])[:12]), f, indent=1)
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
