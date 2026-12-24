"""Navigate by OCR: find a text token and tap its centre."""
import io
import json
import subprocess
import time
import numpy as np
from PIL import Image
import uiautomator2 as u2

S = "R83W90N98RB"
OCR = "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr"
d = u2.connect(S)


def snap(path="/tmp/nav.png"):
    png = subprocess.run(["adb", "-s", S, "exec-out", "screencap", "-p"], capture_output=True, timeout=90).stdout
    with open(path, "wb") as f:
        f.write(png)
    return np.array(Image.open(io.BytesIO(png)).convert("RGB"))


def ocr(path="/tmp/nav.png", timeout=120):
    """OCR the frame (120 s: under ANECompilerService load a single vision_ocr call measures 25-48 s; the
    earlier 25 s / 45 s cutoffs turned that into a no-text frame and wedged the lobby loop).  A hung vision_ocr child (the macOS Vision framework occasionally deadlocks) used to block
    the runner forever - subprocess.run had no timeout, so the bot froze in poll at 0 % CPU with a live result
    screen on the device (runs 49, 50, 51 and 52 on 2026-12-21, ~4 wedges in an hour)."""
    try:
        out = subprocess.run([OCR, path], capture_output=True, text=True, timeout=timeout).stdout
    except subprocess.TimeoutExpired:
        print("  [ocr] vision_ocr timed out - treated as no text")
        return []
    try:
        return json.loads(out)["lines"]
    except Exception:
        return []


def find(lines, *needles):
    for line in lines:
        t = line["text"].replace(" ", "")
        for n in needles:
            if n in t:
                return int((line["x0"] + line["x1"]) / 2), int((line["y0"] + line["y1"]) / 2)
    return None


def tap_text(*needles, wait=2.0, retries=2):
    for _ in range(retries):
        snap()
        ls = ocr()
        p = find(ls, *needles)
        if p:
            print(f"  tap {needles[0]!r} @ {p}")
            d.click(*p)
            time.sleep(wait)
            return True
        time.sleep(1)
    return False


if __name__ == "__main__":
    snap()
    ls = ocr()
    print("texts:", [(line["text"], (int((line["x0"] + line["x1"]) / 2),
                                          int((line["y0"] + line["y1"]) / 2))) for line in ls][:16])
