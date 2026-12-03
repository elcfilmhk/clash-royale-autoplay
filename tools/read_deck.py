"""Read the 8 battle-deck cards (name + level) from the 牌組 screen.

Why this exists: the grid and the hand show card *art*, not names, so card identity had been inferred from
colour histograms against an old deck screenshot. That mapping silently names cards the account does not even
own. The detail popup is ground truth — it prints the card name and level as text.

Method (learned the hard way):
  * dismiss 皇室分紅 with 關閉 first, or the bottom tabs ignore taps;
  * cards tab at (240,1290), then the 牌組 / 收藏 / 我的牌庫 text tabs;
  * tap ~70 px above a level badge to open the popup;
  * leave with the popup's own close area, NOT the hardware back button — back raises
    `確定要離開《部落衝突：皇室戰爭》？` and every later tap lands on that dialog.

    python tools/read_deck.py            # writes data/deck_read.json, prints the deck
"""
import json
import os
import re
import subprocess
import sys
import time

import uiautomator2 as u2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHOTS = os.path.join(ROOT, "shots")
OCR = os.environ.get("OCR_BIN", "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr")
SERIAL = os.environ.get("CRA_SERIAL", "R83W90N98RB")
LVL = re.compile(r"^\d{1,2}級$")
CJK = re.compile(r"^[\u4e00-\u9fff]{2,6}$")
UI_WORDS = {"升級", "稀有度", "類型", "出戰", "牌組", "收藏", "新", "已收集", "競技場",
            "牌庫", "我的牌庫", "移除", "確定", "取消", "獎勵"}


def shot(name="dk"):
    p = os.path.join(SHOTS, f"{name}.jpg")
    with open(p, "wb") as f:
        subprocess.run(["adb", "-s", SERIAL, "exec-out", "screencap", "-p"], stdout=f)
    return p


def ocr(path):
    out = subprocess.run([OCR, path], capture_output=True, text=True)
    try:
        return json.loads(out.stdout)["lines"]
    except Exception:
        return []


def read_popup():
    ls = ocr(shot("dkpop"))
    text = " ".join(t["text"] for t in ls)
    if "確定要離開" in text:
        return "EXIT_DIALOG"
    if "升級" not in text and "稀有度" not in text:
        return None
    levels = [t for t in ls if LVL.match(t["text"].strip())]
    if not levels:
        return None
    # The popup prints the card name in the largest type on the screen, and its level token sits just
    # below that name. Picking "any CJK above a level" grabbed the underlying screen's 出戰牌組 label.
    cand = [t for t in ls
            if CJK.match(t["text"].strip()) and t["text"].strip() not in UI_WORDS]
    if not cand:
        return None
    name_tok = max(cand, key=lambda t: (t["y1"] - t["y0"]))
    near = [t for t in levels
            if abs((t["x0"] + t["x1"]) / 2 - (name_tok["x0"] + name_tok["x1"]) / 2) < 110
            and t["y0"] > name_tok["y0"]]
    if not near:
        return None
    blk = min(near, key=lambda t: t["y0"])
    return name_tok["text"], blk["text"]


def dismiss_exit(d):
    for t in ocr(shot("exitdlg")):
        if "取消" in t["text"]:
            d.click(int((t["x0"] + t["x1"]) / 2), int((t["y0"] + t["y1"]) / 2))
            time.sleep(1.2)
            return True
    return False


def main():
    d = u2.connect(SERIAL)
    ls = ocr(shot("state"))
    text = " ".join(t["text"] for t in ls)
    if "皇室分紅" in text or "關閉" in text:
        for t in ls:
            if "關閉" in t["text"]:
                d.click(int((t["x0"] + t["x1"]) / 2), int((t["y0"] + t["y1"]) / 2))
                time.sleep(1.6)
                break
        ls = ocr(shot("state"))
    if "牌組" not in " ".join(t["text"] for t in ls):
        d.click(240, 1290)
        time.sleep(2.0)
        ls = ocr(shot("state"))

    # deck slots: two rows of four, art centre ~70 px above the badge
    px = [(102, 430), (288, 430), (470, 430), (654, 430),
          (104, 720), (286, 720), (466, 720), (648, 720)]
    out = []
    for i, (x, y) in enumerate(px):
        got = None
        for attempt in range(3):
            d.click(x, y)
            time.sleep(1.6)
            got = read_popup()
            if got == "EXIT_DIALOG":
                dismiss_exit(d)
                continue
            if got:
                break
        if got in (None, "EXIT_DIALOG"):
            out.append({"slot": i, "name_zh": None, "level": None})
            print(f"  slot {i}: unread")
            continue
        name, level = got
        out.append({"slot": i, "name_zh": name, "level": level})
        print(f"  slot {i}: {name} {level}")
        # close by tapping above the popup, then make sure we are back on the grid
        d.click(400, 120)
        time.sleep(1.2)
        if "確定要離開" in " ".join(t["text"] for t in ocr(shot("close"))):
            dismiss_exit(d)

    p = os.path.join(ROOT, "data", "deck_read.json")
    json.dump(out, open(p, "w"), ensure_ascii=False, indent=1)
    print(f"\nwrote {p}")
    print("deck:", [(c["name_zh"], c["level"]) for c in out])


if __name__ == "__main__":
    sys.exit(main())
