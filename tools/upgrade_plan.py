"""Rank the cards that can actually be upgraded right now.

Deterministic and offline: it reads `data/collection.json` (level, copies "have/need") and gold, and prints a
worklist. It deliberately does NOT know gold prices - Clash Royale prices change and differ by rarity, and a
hardcoded table that is wrong by one row spends the wrong 4,000 gold. The actuator reads the real price off the
card panel (`升級 使用 N`) and refuses anything above the gold it has.

Usage:
    python3 tools/upgrade_plan.py                 # human table
    python3 tools/upgrade_plan.py --json          # machine worklist for the actuator
    python3 tools/upgrade_plan.py --reserve 20000 --deck-only
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLLECTION = os.path.join(ROOT, "data", "collection.json")
DECKS = os.path.join(ROOT, "data", "decks.json")


def parse_copies(s):
    """'114/100' -> (114, 100). Anything unparsable -> (0, 0), which is never upgradeable."""
    try:
        have, need = str(s).split("/")
        return int(have.strip()), int(need.strip())
    except (ValueError, AttributeError):
        return 0, 0


def deck_cards(path=DECKS):
    """Names used by the active ladder deck - those upgrades pay first."""
    try:
        d = json.load(open(path))
    except (OSError, ValueError):
        return set()
    names = set()
    for deck in (d.get("decks") or {}).values():
        for c in (deck.get("cards") or []):
            names.add(c if isinstance(c, str) else c.get("name"))
    return {n for n in names if n}


def plan(collection_path=COLLECTION, reserve=20000, deck_only=False, max_level=14):
    d = json.load(open(collection_path))
    gold = int(d.get("gold") or 0)
    budget = max(0, gold - reserve)
    deck = deck_cards()
    out = []
    for name, c in (d.get("cards") or {}).items():
        lvl = int(c.get("level") or 1)
        have, need = parse_copies(c.get("copies"))
        ready = need > 0 and have >= need
        out.append({
            "name": name, "zh": c.get("zh"), "level": lvl, "copies": c.get("copies"),
            "have": have, "need": need, "copies_ready": ready, "in_deck": name in deck,
            "level_gap": max(0, 9 - lvl),
        })
    cand = [c for c in out if c["copies_ready"] and c["level"] < max_level
            and (c["in_deck"] or not deck_only)]
    # Deck first, then the cards furthest behind the ladder average, then the biggest copy surplus.
    cand.sort(key=lambda c: (not c["in_deck"], -c["level_gap"], -(c["have"] - c["need"]), c["name"]))
    return {"gold": gold, "reserve": reserve, "budget": budget,
            "deck_cards": sorted(deck), "candidates": cand,
            "blocked": [c for c in out if not c["copies_ready"] and c["level"] < 9]}


def render(p):
    lines = [f"gold {p['gold']:,} (reserve {p['reserve']:,} -> spendable {p['budget']:,})"]
    if not p["candidates"]:
        lines.append("No card has enough copies for its next level - the block should run, upgrades wait.")
    else:
        lines.append(f"{len(p['candidates'])} upgradeable now, deck cards first:")
        for c in p["candidates"]:
            tag = "DECK" if c["in_deck"] else "    "
            lines.append(f"  {tag} {c['name']:<16} {c['level']}->{c['level']+1}  copies {c['copies']}")
    blocked = p["blocked"]
    if blocked:
        lines.append(f"{len(blocked)} blocked on copies: " +
                     ", ".join(f"{c['name']} {c['copies']}" for c in blocked[:10]))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true", help="machine worklist for the actuator")
    ap.add_argument("--reserve", type=int, default=20000, help="gold never to spend (default 20000)")
    ap.add_argument("--deck-only", action="store_true", help="only cards in the active deck")
    ap.add_argument("--collection", default=COLLECTION)
    a = ap.parse_args()
    p = plan(a.collection, a.reserve, a.deck_only)
    print(json.dumps(p, ensure_ascii=False, indent=2) if a.json else render(p))


if __name__ == "__main__":
    sys.exit(main())
