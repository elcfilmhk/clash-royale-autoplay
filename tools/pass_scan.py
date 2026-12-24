#!/usr/bin/env python3
"""Scan the Royale Pass track top->bottom, logging every free-lane 領取 (x<320)."""
import json, subprocess, sys, time

ADB = ["adb", "-s", "R83W90N98RB", "shell"]
OCR = "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr"
SHOT = "/Users/jerryho/.hermes/cache/scratch/cra/shots/_scan.png"
JSON = "/Users/jerryho/.hermes/cache/scratch/cra/shots/_scan.json"


def shot():
    png = subprocess.run(["adb", "-s", "R83W90N98RB", "exec-out", "screencap", "-p"],
                         capture_output=True).stdout
    open(SHOT, "wb").write(png)
    subprocess.run([OCR, SHOT], stdout=open(JSON, "w"), stderr=subprocess.DEVNULL)
    d = json.load(open(JSON))
    return [l for l in (d.get("lines") or []) if (l.get("conf") or 0) >= 0.3]


def claims(lines):
    out = []
    for l in lines:
        t = l["text"].strip()
        if "領取" not in t or "獎勵" in t or "已" in t:
            continue
        x = (l["x0"] + l["x1"]) / 2
        y = (l["y0"] + l["y1"]) / 2
        if x < 320:
            out.append({"x": round(x), "y": round(y), "t": t})
    return out


# scroll to top
for _ in range(10):
    subprocess.run(ADB + ["input", "swipe", "287", "500", "287", "1000", "600"])
    time.sleep(1.2)

found = []
seen = set()
for step in range(14):
    lines = shot()
    for c in claims(lines):
        k = (c["x"] // 20, c["y"] // 20)
        if k not in seen:
            seen.add(k)
            found.append({"step": step, **c})
    subprocess.run(ADB + ["input", "swipe", "287", "900", "287", "480", "700"])
    time.sleep(1.2)

print(json.dumps(found, ensure_ascii=False, indent=1))
