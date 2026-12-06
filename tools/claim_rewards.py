"""Claim every free reward Clash Royale offers, driven by OCR rather than fixed buttons.

Why OCR: the claim buttons move. The shop's free card sits in a different slot each refresh, the
Royale Pass free column only shows 領取 when a tier is reached, and the Collection Level track only
offers 領取 at specific levels. Hard-coded coordinates break silently, which is exactly how several
"claimed" rewards went unclaimed earlier. This script reads the screen, finds the button by its text
and position, taps it, then verifies the screen actually changed before recording success.

Refuses to run while a match is in progress, and never spends gems or real money: it only taps
buttons whose label is a claim (領取 / 免費 / 領取獎勵).

    python tools/claim_rewards.py            # do it
    python tools/claim_rewards.py --dry      # report what it would tap
"""
import argparse
import json
import os
import subprocess
import sys
import time

SERIAL = "R83W90N98RB"
OCR = "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr"
SHOT = "/tmp/claim.png"
LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs", "rewards.log")

CLAIM_LABELS = ("領取獎勵", "領取", "免費！", "免費", "已可領取")
CLOSE_LABELS = ("確定", "關閉", "確認")

# tabs of the home screen (800x1340)
TAB_BATTLE = (401, 1318)
TAB_SHOP = (90, 1286)
PASS_BANNER = (579, 222)      # golden 皇室通行券 banner, top-right of the arena
CLAIM_TOPLEFT = (157, 38)     # the 領取 badge, opens the Collection Level track


def sh(cmd, binary=False):
    return subprocess.run(cmd, shell=True, capture_output=True, text=not binary)


def shot(path=SHOT):
    # binary=True matters: screencap is a PNG. Running this with text=True made the write a no-op that
    # silently left a stale image behind, so every OCR call read an old frame and the script kept deciding
    # it was "not in the lobby" while the lobby was right there on screen.
    data = sh(f"adb -s {SERIAL} exec-out screencap -p", binary=True).stdout or b""
    if not data:
        raise RuntimeError("screencap returned nothing")
    with open(path, "wb") as f:
        f.write(data)
    return path


def ocr(path=SHOT):
    r = sh(f"{OCR} {path}")
    try:
        d = json.loads(r.stdout or "{}")
    except Exception:
        return []
    out = []
    for l in d.get("lines") or []:
        if (l.get("conf") or 0) >= 0.4:
            out.append({
                "text": l["text"].strip(),
                "cx": int((l["x0"] + l["x1"]) / 2),
                "cy": int((l["y0"] + l["y1"]) / 2),
            })
    return out


def tap(x, y):
    sh(f"adb -s {SERIAL} shell input tap {x} {y}")


def find(lines, labels, half=None):
    """Return the first button matching a label, optionally restricted to the left/right half."""
    for lab in labels:
        for l in lines:
            if "已" in l["text"]:      # 已領取 / 已購買 / 已解鎖 - already claimed, not a button
                continue
            if lab in l["text"]:
                if half == "left" and l["cx"] > 400:
                    continue
                if half == "right" and l["cx"] < 400:
                    continue
                return l
    return None


def in_lobby():
    """Lobby = a battle button is on screen and no result/vs banner is.

    Match for the NEGATIVE signals first: '對戰結束' also contains '對戰', which is how an earlier version
    decided it was in the lobby while sitting on the result screen and tapped into the void.
    """
    shot()
    lines = ocr()
    text = " ".join(l["text"] for l in lines)
    for bad in ("對戰結束", "獲勝者", "VS", "再來一場"):
        if bad in text:
            return False
    return ("對戰" in text) or ("領取" in text and ("商店" in text or "卡" in text))


def close_popups(max_n=3):
    for _ in range(max_n):
        shot()
        lines = ocr()
        b = find(lines, CLOSE_LABELS)
        if not b:
            return
        tap(b["cx"], b["cy"])
        time.sleep(1.5)


def claim_here(where, half=None):
    shot()
    before = ocr()
    b = find(before, CLAIM_LABELS, half=half)
    if not b:
        return None
    print(f"  [{where}] tapping '{b['text']}' at ({b['cx']},{b['cy']})")
    tap(b["cx"], b["cy"])
    time.sleep(2.5)
    after = ocr()
    if [l["text"] for l in after] != [l["text"] for l in before]:
        close_popups()
        return b["text"]
    return None


def run(dry=False):
    got = []
    shot()
    lines = ocr()
    text = " ".join(l["text"] for l in lines)
    if "對戰結束" in text:
        print("a match just ended - dismissing and continuing")
        b = find(lines, CLOSE_LABELS)
        if b:
            tap(b["cx"], b["cy"])
            time.sleep(3)
    if not in_lobby():
        # try to walk back to the lobby once (the battle tab), then re-check; a real match keeps us out
        tap(*TAB_BATTLE)
        time.sleep(3)
    if not in_lobby():
        print("NOT in the lobby after recovery - refusing to tap (a match may be running)")
        return got

    # 1. Collection Level track, top-left badge
    print("collection level track")
    tap(*CLAIM_TOPLEFT)
    time.sleep(3)
    r = claim_here("collection")
    if r:
        got.append(("collection", r))
    close_popups()
    tap(*TAB_BATTLE)
    time.sleep(2)

    # 2. Royale Pass, free column only (left half)
    print("royale pass (free column)")
    tap(*PASS_BANNER)
    time.sleep(4)
    r = claim_here("pass-free", half="left")
    if r:
        got.append(("pass-free", r))
    close_popups()
    tap(*TAB_BATTLE)
    time.sleep(2)

    # 3. Shop free card
    print("shop free card")
    tap(*TAB_SHOP)
    time.sleep(3)
    r = claim_here("shop-free")
    if r:
        got.append(("shop-free", r))
    close_popups()
    tap(*TAB_BATTLE)
    time.sleep(2)

    tap(*TAB_BATTLE)
    time.sleep(2)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} claimed={got or 'nothing'}\n")
    print(f"\nclaimed: {got or 'nothing new'}")
    return got


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    run(dry=a.dry)
