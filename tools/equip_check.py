"""Which deck is actually equipped? Ask the game, not a JSON file.

data/decks.json only tells the hand reader what to EXPECT. Nothing in the bot changes the in-game deck, so the two
can drift silently - and they did: on 2026-12-12 every "team B" run was launched with --deck battle-ram-spawn while
the tablet still had the ladder deck equipped. The reader was told to expect Battle Ram, Valkyrie, Cannon and
Arrows while Knight, Minions and Spear Goblins were on screen, which produces exactly the low confidence we then
spent two days blaming on the decoder.

Usage:
    python3 tools/equip_check.py            # read the tablet, print what is equipped and which deck it matches
    python3 tools/equip_check.py --json     # machine readable

The matching function is pure so it can be tested without a device.
"""
import argparse
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DECKS = os.path.join(ROOT, "data", "decks.json")
SER = os.environ.get("CRA_SERIAL", "R83W90N98RB")
OCR = "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr"

# Chinese names as printed on the deck screen -> the English names used everywhere else. Only the cards this
# account owns are listed; an unknown glyph pair fails loudly instead of guessing.
ZH_TO_EN = {
    "騎士": "Knight", "弓箭手": "Archers", "亡靈": "Minions", "哥布林投矛手": "Spear Goblins",
    "哥布林": "Goblins", "火球": "Fireball", "巨人": "Giant", "迷你皮卡": "Mini P.E.K.K.A",
    "火槍手": "Musketeer", "野蠻人": "Barbarians", "骷髏兵": "Skeletons", "炸彈人": "Bomber",
    "墓碑": "Tombstone", "哥布林小屋": "Goblin Hut", "哥布林牢籠": "Goblin Cage", "加農炮": "Cannon",
    "瓦基麗武神": "Valkyrie", "戰鬥公羊": "Battle Ram", "萬箭齊發": "Arrows", "弓箭": "Arrows",
}


def match_deck(names, decks):
    """Return (deck_name, missing, extra) for the best-matching deck, or (None, ...) if nothing matches.

    A deck matches when the set of its eight cards equals the set of eight names read from the screen. Order and
    duplicates are ignored: the reader only needs the card SET to build templates.
    """
    want = set(names)
    best = None
    for name, deck in (decks.get("decks") or {}).items():
        cards = deck.get("cards") or []
        if set(cards) == want:
            return name, [], []
        overlap = len(set(cards) & want)
        if best is None or overlap > best[1]:
            best = (name, overlap, sorted(set(cards) - want), sorted(want - set(cards)))
    # NO fuzzy match. An earlier version accepted a 6-of-8 overlap "to be helpful", which is precisely how a wrong
    # deck gets played for two days: the reader is told eight cards when the board has eight different ones, and
    # every low-confidence reading after that measures the lie. Exact set or nothing.
    if best:
        return None, best[2], best[3]
    return None, sorted(want), []


def read_screen_slots(verbose=False):
    """Tap each of the eight deck slots and read the card name under it."""
    png = "/tmp/equip_check.png"
    slots = [(123, 515), (307, 515), (489, 515), (673, 515),
             (124, 785), (307, 785), (488, 785), (673, 785)]
    names = []
    for i, (x, y) in enumerate(slots, 1):
        subprocess.run(["adb", "-s", SER, "shell", "input", "tap", str(x), str(y)], capture_output=True)
        time.sleep(2.2)
        raw = subprocess.run(["adb", "-s", SER, "exec-out", "screencap", "-p"], capture_output=True).stdout
        open(png, "wb").write(raw)
        out = subprocess.run([OCR, png], capture_output=True, text=True).stdout
        name = None
        try:
            for l in json.loads(out).get("lines", []):
                if l.get("conf", 0) < 0.3:
                    continue
                cx = int((l["x0"] + l["x1"]) / 2)
                cy = int((l["y0"] + l["y1"]) / 2)
                if abs(cx - x) < 110 and 460 <= cy <= 505:
                    cand = l["text"].strip()
                    if cand in ZH_TO_EN:
                        name = ZH_TO_EN[cand]
                        break
        except Exception:
            pass
        names.append(name)
        if verbose:
            print(f"  slot {i}: {name}", flush=True)
        time.sleep(0.6)
    return names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--deck-file", default=DECKS)
    args = ap.parse_args()

    names = read_screen_slots(verbose=not args.json)
    if any(n is None for n in names):
        missing_slots = [i + 1 for i, n in enumerate(names) if n is None]
        print(f"could not read slots {missing_slots}; refusing to guess", file=sys.stderr)
        return 2

    decks = json.load(open(args.deck_file))
    deck_name, missing, extra = match_deck(names, decks)
    result = {"read": names, "deck": deck_name, "missing_from_deck": missing, "not_in_read": extra}
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(f"read: {', '.join(names)}")
        print(f"matches deck: {deck_name or 'NONE'}")
        if missing:
            print(f"  on screen but not in that deck: {', '.join(missing)}")
        if extra:
            print(f"  in that deck but not on screen: {', '.join(extra)}")
    return 0 if deck_name else 1


if __name__ == "__main__":
    sys.exit(main())
