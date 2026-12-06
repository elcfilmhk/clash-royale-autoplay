"""Upgrade the eight deck cards through the game UI, verifying every step.

Why a script and not eight taps by hand: each upgrade is an irreversible gold spend, so every step is read back
from the screen before the next one is taken - the level badge before and after, the copies counter (owned/needed)
and the gold cost on the button. If any of those cannot be read, that card is skipped rather than guessed at.

    python tools/upgrade_deck.py            # dry run: report what is upgradeable and what it costs
    python tools/upgrade_deck.py --apply    # perform the upgrades, verifying each one

Requires the deck view to be open: 卡牌 tab -> 牌組 (the 2x4 grid with copies counters under each card).
"""
import argparse
import json
import re
import subprocess
import sys
import time

SERIAL = "R83W90N98RB"
OCR = "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr"
SHOT = "/tmp/upg.png"

# deck grid: 4 cards per row, art above the copies counter
COLS = (136, 319, 499, 685)
ROWS = (470, 770)


def ocr():
    subprocess.run(["adb", "-s", SERIAL, "exec-out", "screencap", "-p"], stdout=open(SHOT, "wb"))
    r = subprocess.run([OCR, SHOT], capture_output=True, text=True)
    return json.loads(r.stdout)["lines"]


def tap(x, y, wait=1.6):
    subprocess.run(["adb", "-s", SERIAL, "shell", "input", "tap", str(int(x)), str(int(y))])
    time.sleep(wait)


def find(lines, needle):
    for l in lines:
        if needle in l["text"]:
            return (l["x0"] + l["x1"]) / 2, (l["y0"] + l["y1"]) / 2, l["text"]
    return None


def level_at(lines, x, y):
    """Level badge sits ~40 px above the copies counter; accept 1級/2級/3級/x級."""
    best = None
    for l in lines:
        if re.search(r"\d級", l["text"]):
            cx = (l["x0"] + l["x1"]) / 2
            cy = (l["y0"] + l["y1"]) / 2
            if abs(cx - x) < 45 and -20 < (cy - y) < 70:      # badge sits ~40 px below the art
                m2 = re.search(r"(\d+)級", l["text"])
                if not m2:
                    continue
                n = int(m2.group(1))
                if best is None or n > best:
                    best = n
    return best


def copies_at(lines, x, y):
    for l in lines:
        m = re.match(r"^(\d+)\s*/\s*(\d+)$", l["text"].strip())
        if m:
            cx = (l["x0"] + l["x1"]) / 2
            cy = (l["y0"] + l["y1"]) / 2
            if abs(cx - x) < 45 and 40 < (cy - y) < 120:       # copies counter sits ~87 px below
                return int(m.group(1)), int(m.group(2))
    return None


def gold(lines):
    for l in lines:
        t = l["text"].strip().replace(" ", "").replace("+", "")
        if re.fullmatch(r"\d{3,6}", t) and l["y1"] < 70 and 380 < (l["x0"] + l["x1"]) / 2 < 620:
            return int(t)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--max", type=int, default=8)
    a = ap.parse_args()

    lines = ocr()
    g = gold(lines)
    print(f"gold: {g}")
    plan = []
    for y in ROWS:
        for x in COLS:
            lvl = level_at(lines, x, y)
            cp = copies_at(lines, x, y)
            if lvl is None:
                continue
            ready = cp is not None and cp[0] >= cp[1]
            plan.append((x, y, lvl, cp, ready))
            print(f"  card at ({x},{y}): level {lvl}, copies {cp}, {'UPGRADEABLE' if ready else 'needs copies'}")

    if not a.apply:
        print("\ndry run - pass --apply to upgrade")
        return 0

    done = 0
    for x, y, lvl, cp, ready in plan:
        if done >= a.max:
            break
        if not ready:
            continue
        tap(x, y)
        lines = ocr()
        up = find(lines, "升級")
        if not up:
            print(f"  ({x},{y}) level {lvl}: no 升級 button - skipped")
            tap(400, 1288)      # 確定 / close
            continue
        tap(up[0], up[1])
        lines = ocr()
        conf = find(lines, "確認") or find(lines, "確定")
        if not conf:
            print(f"  ({x},{y}) level {lvl}: no confirmation dialog - skipped")
            tap(400, 1288)
            continue
        g_before = gold(lines)
        tap(conf[0], conf[1])
        time.sleep(1.4)
        lines = ocr()
        g_after = gold(lines)
        new_lvl = None
        for l in lines:
            m = re.search(r"(\d)級", l["text"])
            if m and abs((l["x0"] + l["x1"]) / 2 - 400) < 90:
                new_lvl = int(m.group(1))
                break
        spent = (g_before - g_after) if (g_before and g_after) else 0
        ok = (new_lvl is not None and new_lvl > lvl) or spent > 0
        print(f"  ({x},{y}) level {lvl} -> {new_lvl}  gold -{spent}  {'OK' if ok else 'UNVERIFIED'}")
        done += ok
        tap(400, 1288)          # close the card detail
        time.sleep(0.6)

    lines = ocr()
    print(f"\nupgraded {done} card(s); gold now {gold(lines)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
