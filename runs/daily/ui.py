import json, subprocess, time

SERIAL = "R83W90N98RB"
OCR = "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr"
DIR = "/Users/jerryho/.hermes/cache/scratch/cra/runs/daily"


def snap(name="cur"):
    path = f"{DIR}/{name}.png"
    data = subprocess.run(f"adb -s {SERIAL} exec-out screencap -p", shell=True, capture_output=True).stdout
    assert data, "screencap empty"
    open(path, "wb").write(data)
    return path


def ocr(path, conf=0.2):
    r = subprocess.run(f"{OCR} {path}", shell=True, capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    out = []
    for l in d.get("lines") or []:
        if (l.get("conf") or 0) < conf:
            continue
        out.append({"text": l["text"].strip(), "cx": int((l["x0"] + l["x1"]) / 2),
                    "cy": int((l["y0"] + l["y1"]) / 2)})
    return out


def tap(x, y, wait=2.0):
    subprocess.run(f"adb -s {SERIAL} shell input tap {x} {y}", shell=True)
    time.sleep(wait)


def swipe(x1, y1, x2, y2, ms=1100, wait=1.5):
    subprocess.run(f"adb -s {SERIAL} shell input swipe {x1} {y1} {x2} {y2} {ms}", shell=True)
    time.sleep(wait)


def back(wait=2.0):
    subprocess.run(f"adb -s {SERIAL} shell input keyevent 4", shell=True)
    time.sleep(wait)


def show(name="cur", conf=0.2):
    p = snap(name)
    ls = ocr(p, conf)
    for l in ls:
        print(f"{l['cy']:5d} {l['cx']:5d}  {l['text']}")
    return ls


def text(ls=None, name="cur", conf=0.2):
    if ls is None:
        ls = ocr(snap(name), conf)
    return " ".join(l["text"] for l in ls)
