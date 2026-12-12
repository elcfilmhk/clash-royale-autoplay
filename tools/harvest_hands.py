"""Harvest hand-slot crops from recorded matches. No labels yet - this is the raw material.

Why this exists: the hand reader's mean margin on a CORRECT deck is 0.056 against the 0.12 gate, and lowering the
gate was already tested in v9.7 (42%, -110 trophies). The features cannot be tuned further; what is missing is
labelled data. There are 600+ archived clips and the bot already knows which 8 cards are in the deck, so every
frame carries 4 crops from a known set of 8 - enough to fit a classifier if they are collected.

Crops are written at native scale next to a manifest line per crop:
    {"clip": ..., "t": 41.0, "slot": 2, "path": "...", "deck": "spear-giant"}

Labels are NOT guessed here. The deck rotation (which of the 8 is possible at each moment) is the labelling pass,
and it must be applied separately so a wrong guess cannot silently become training data.
"""
import argparse
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# hand slot centres on the native 800x1340 battle frame (autoplay/cards.py documents the same geometry)
NATIVE_SLOTS = [256, 396, 540, 676]   # matches autoplay.senses.SLOTS on the native 800x1340 frame
NATIVE_CY, NATIVE_HW, NATIVE_HH = 1190, 70, 78   # same as senses.SLOTS y; half-width 70 = card half-width
NATIVE_W, NATIVE_H = 800, 1340


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                          "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    try:
        w, h = [int(x) for x in out.split(",")[:2]]
        return w, h
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", default=os.path.expanduser("~/.hermes/cra/videos"))
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "hand_crops"))
    ap.add_argument("--limit", type=int, default=20, help="clips to process")
    ap.add_argument("--frames", type=int, default=6, help="frames per clip")
    ap.add_argument("--deck", default=os.environ.get("CRA_DECK", "spear-giant"))
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    manifest = os.path.join(args.out, "manifest.jsonl")
    clips = []
    for dirpath, _, files in os.walk(args.clips):
        for f in files:
            if f.endswith("_web.mp4"):
                clips.append(os.path.join(dirpath, f))
    clips.sort()
    clips = clips[-args.limit:]

    n = 0
    with open(manifest, "a") as man:
        for clip in clips:
            dims = probe(clip)
            if not dims:
                continue
            w, h = dims
            sx, sy = w / NATIVE_W, h / NATIVE_H
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                        "-of", "default=nw=1:nk=1", clip],
                                       capture_output=True, text=True).stdout or 180)
            tag = os.path.basename(clip).replace("_1_web.mp4", "")
            for i in range(args.frames):
                t = dur * (0.1 + 0.8 * i / max(args.frames - 1, 1))
                frame = f"/tmp/harvest_{tag}.png"
                subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                                "-ss", f"{t:.1f}", "-i", clip, "-frames:v", "1", frame], capture_output=True)
                if not os.path.exists(frame):
                    continue
                for slot, cx in enumerate(NATIVE_SLOTS, 1):
                    left = int((cx - NATIVE_HW) * sx)
                    top = int((NATIVE_CY - NATIVE_HH) * sy)
                    cw = int(2 * NATIVE_HW * sx)
                    ch = int(2 * NATIVE_HH * sy)
                    name = f"{tag}_{i}_{slot}.jpg"
                    path = os.path.join(args.out, name)
                    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", frame,
                                    "-vf", f"crop={cw}:{ch}:{left}:{top}", path], capture_output=True)
                    if os.path.exists(path):
                        man.write(json.dumps({"clip": os.path.basename(clip), "t": round(t, 1),
                                              "slot": slot, "path": name, "deck": args.deck}) + "\n")
                        n += 1
                os.remove(frame)
    print(f"harvested {n} crops from {len(clips)} clips -> {args.out}")
    print(f"manifest: {manifest}")


if __name__ == "__main__":
    main()
