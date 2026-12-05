"""Review one match from its log + the frames the bot dumped (CRA_DUMP=1).

Distinct from tools/review_match.py, which re-reads an mp4. This one answers "did the bot do what the strategy
asked, on this specific match" from the instrumented log, and builds an mp4 from the frames the bot itself saw
(annotated by the runner with a green cross at the aim and a red circle on the landed unit).

    python tools/review_log.py                          # newest log + newest frame dump
    python tools/review_log.py runs/x.log runs/frames/183000 --no-video
"""
import argparse
import glob
import os
import re
import statistics
import subprocess
import sys
from collections import Counter


def newest(pattern):
    f = sorted(glob.glob(pattern), key=os.path.getmtime)
    return f[-1] if f else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log", nargs="?")
    ap.add_argument("frames", nargs="?")
    ap.add_argument("--no-video", action="store_true")
    a = ap.parse_args()
    log = a.log or newest("runs/*.log")
    frames = a.frames or (newest("runs/frames/*") if glob.glob("runs/frames/*") else None)
    if not log or not os.path.exists(log):
        print("no log found")
        return 1
    txt = open(log, encoding="utf-8", errors="replace").read()

    print(f"review: {log}")
    res = re.findall(r"RESULT: (\w+).*?deploys=(\d+) defends=(\d+)", txt)
    if res:
        print(f"  result: {res[-1][0]}  deploys={res[-1][1]} defends={res[-1][2]}")

    dep = re.search(r"deploys: confirmed hand=(\d+) elixir=(\d+) \| retried=(\d+) gaveup=(\d+) "
                    r"unknown=(\d+) unaffordable=(\d+)", txt)
    if dep:
        hand, elx, ret, give, unk, unaff = map(int, dep.groups())
        confirmed = hand + elx
        total = confirmed + give + unk
        rate = (100.0 * confirmed / total) if total else 0.0
        print(f"  deploys: {confirmed} confirmed ({rate:.0f}%), {ret} retried, {give} gave up, "
              f"{unk} unknown, {unaff} skipped as unaffordable")

    place = re.search(r"placement: (\d+) audited, median spawn err (\d+)px \(([\d.]+) tiles\).*?"
                      r"lane (\d+)/(\d+) correct, depth (\d+)/(\d+)", txt, re.S)
    if place:
        n, med, tiles, lane, lane_n, depth, depth_n = place.groups()
        print(f"  placement: {n} audited, median {med}px ({tiles}t); lane {lane}/{lane_n}; depth {depth}/{depth_n}")
    print(f"  opening-window deploys: {len(re.findall(r'OPENING CYCLE', txt))}")

    # Mode mix and PUSH PAIRING. A deploy is "paired" if another deploy follows it within one decision cycle
    # (~12 s at the measured 6-8 s per deploy), which is what a supported push looks like in a log; the old
    # 3-second window measured nothing, because a single deploy including verification takes 5-6 s.
    modes = {"DEFEND": 0, "SUPPORT": 0, "PUSH": 0, "CYCLE": 0, "SPELL": 0}
    for line in txt.splitlines():
        for k in modes:
            if re.search(rf"t=\s*[\d.]+s\s+{k}", line):
                modes[k] += 1
    print(f"  modes: " + ", ".join(f"{k}={v}" for k, v in modes.items() if v))
    stamps = []
    for line in txt.splitlines():
        m = re.match(r"^(\d{10}\.\d{3})", line)
        if m and re.search(r"t=\s*[\d.]+s\s.*->", line):
            stamps.append(float(m.group(1)))
    if len(stamps) > 1:
        gaps = [b - a for a, b in zip(stamps, stamps[1:])]
        paired = sum(1 for g in gaps if g <= 12)
        print(f"  pairing: {paired}/{len(stamps)} deploys within 12 s of the previous one "
              f"(median gap {statistics.median(gaps):.1f} s)")

    errs = [float(x) for x in re.findall(r"\[place\].*?err=\s*([\d.]+)px", txt)]
    if len(errs) > 3:
        q = statistics.quantiles(errs, n=4)
        print(f"  placement err quartiles: {q[0]:.0f}/{q[1]:.0f}/{q[2]:.0f}px")

    retries = re.findall(r"no spend - retry at x=(\d+) \(was (\d+)\)", txt)
    if retries:
        print("  retries by slot:", dict(Counter(was for _, was in retries)))
    unread = len(re.findall(r"unreadable - no verdict", txt))
    if unread:
        print(f"  deploys with no verdict (unreadable elixir): {unread}")
    dups = len(re.findall(r"ambiguous read", txt))
    if dups:
        print(f"  ambiguous hand reads: {dups}")

    if frames and not a.no_video:
        tag = os.path.basename(frames)
        out = f"runs/review-{tag}.mp4"
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "2",
                            "-pattern_type", "glob", "-i", f"{frames}/*.jpg",
                            "-vf", "scale=440:-2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "25", out],
                           capture_output=True, text=True)
        print(f"  video: {out} ({os.path.getsize(out)/1e6:.1f} MB)" if r.returncode == 0
              else f"  video failed: {r.stderr[-300:]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
