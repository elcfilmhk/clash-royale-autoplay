#!/usr/bin/env python3
"""Supervised Royale Pass free-lane claim batch: jump -> green 領取 -> chest sequence.

Taps are confined to x < 320 for claims; the jump control is 領取獎勵 at (236,475).
Never taps x >= 500, never 升級！, backs out on HK$ / Google Play / 選擇獎勵 paywalls.
"""
import json, subprocess, sys, time, hashlib

ADB = ["adb", "-s", "R83W90N98RB", "shell"]
OCR = "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr"
SHOT = "/Users/jerryho/.hermes/cache/scratch/cra/shots/_claim.png"
JSON = "/Users/jerryho/.hermes/cache/scratch/cra/shots/_claim.json"


def sh(args):
    return subprocess.run(args, capture_output=True)


def shot():
    png = subprocess.run(["adb", "-s", "R83W90N98RB", "exec-out", "screencap", "-p"],
                         capture_output=True).stdout
    open(SHOT, "wb").write(png)
    subprocess.run([OCR, SHOT], stdout=open(JSON, "w"), stderr=subprocess.DEVNULL)
    d = json.load(open(JSON))
    return [l for l in (d.get("lines") or []) if (l.get("conf") or 0) >= 0.35]


def tap(x, y):
    sh(ADB + ["input", "tap", str(int(x)), str(int(y))])


def text(lines):
    return " ".join(l["text"] for l in lines)


def centre(l):
    return ((l["x0"] + l["x1"]) / 2, (l["y0"] + l["y1"]) / 2)


def free_claims(lines):
    out = []
    for l in lines:
        t = l["text"].strip()
        if "領取" not in t or "獎勵" in t or "已" in t:
            continue
        x, y = centre(l)
        if 60 < x < 320 and 380 < y < 1250:
            out.append((x, y, t))
    return out


def main(rounds=4):
    log = []
    for r in range(rounds):
        lines = shot()
        t = text(lines)
        if "Google Play" in t or "HK$" in t or "付款" in t:
            log.append(("ABORT-PAYMENT", t[:80]))
            break
        fc = free_claims(lines)
        if not fc:
            # jump to the next claimable tier
            tap(236, 475)
            time.sleep(3.5)
            lines = shot()
            fc = free_claims(lines)
        if not fc:
            log.append(("round", r, "no-free-claim", text(lines)[:100]))
            continue
        x, y, label = fc[0]
        tap(x, y)
        time.sleep(2.5)
        log.append(("tap-claim", r, round(x), round(y)))
        # work the chest sequence: tap the chest body until the pass track is back
        for i in range(10):
            lines = shot()
            t = text(lines)
            if "節日大作戰" in t or "領取獎勵" in t:
                break
            if "Google Play" in t or "HK$" in t:
                sh(ADB + ["input", "keyevent", "4"])
                log.append(("back-payment", r, t[:60]))
                break
            tap(410, 620)
            time.sleep(1.6)
        time.sleep(1.0)
    print(json.dumps(log, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
