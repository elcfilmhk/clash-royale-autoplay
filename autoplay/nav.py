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


def ocr(path="/tmp/nav.png"):
    out = subprocess.run([OCR, path], capture_output=True, text=True).stdout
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
