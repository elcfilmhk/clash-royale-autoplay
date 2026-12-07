"""Review a recorded match: timeline of tower damage and enemy presence, plus a contact sheet.

Guessing from the text log kept producing wrong explanations ("the bot was blind", "spells whiffed") because the
log only holds decisions, not what the screen showed. A recording can be re-read frame by frame:

    python tools/review_match.py runs/videos/151342_1.mp4
    python tools/review_match.py runs/videos/151342_1.mp4 --every 2 --sheet shots/review.jpg

For every sampled frame it reports our tower bars, the enemy tower bars, and how many enemy troops the ONNX
detector sees, then writes one contact sheet with the timestamp burned in so a specific moment can be inspected
at full resolution afterwards.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from autoplay.senses import Senses  # noqa: E402


def frames(video, every, outdir):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video,
                    "-vf", f"fps=1/{every}", os.path.join(outdir, "f%04d.png")], check=True)
    return sorted(os.path.join(outdir, f) for f in os.listdir(outdir) if f.endswith(".png"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--every", type=float, default=3.0)
    ap.add_argument("--sheet", default="shots/review.jpg")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--tile", type=int, default=180)
    a = ap.parse_args()

    sen = Senses()
    rows = []
    with tempfile.TemporaryDirectory() as td:
        files = frames(a.video, a.every, td)
        for i, p in enumerate(files):
            img = np.array(Image.open(p).convert("RGB"))
            try:
                st = sen.read(img)
            except Exception as e:
                rows.append({"t": round(i * a.every, 1), "err": str(e)[:40]})
                continue
            ours = sum(b.get("w", 0) for b in (st.get("our_towers") or []))
            theirs = sum(b.get("w", 0) for b in (st.get("enemy_towers") or []))
            rows.append({"t": round(i * a.every, 1), "elixir": st.get("elixir"),
                         "our_bars": ours, "their_bars": theirs,
                         "enemies": len(st.get("enemy_units") or []),
                         "threats": len(st.get("threats") or []),
                         "hand": [h.get("name") for h in (st.get("hand") or [])]})

        # contact sheet: every frame, downscaled, timestamp drawn on
        cols = a.cols
        nrows = (len(files) + cols - 1) // cols
        W = cols * a.tile
        H = nrows * int(a.tile * 1.68)
        sheet = Image.new("RGB", (W, H), (15, 15, 18))
        dr = ImageDraw.Draw(sheet)
        for i, p in enumerate(files):
            im = Image.open(p).convert("RGB").resize((a.tile, int(a.tile * 1.675)))
            x, y = (i % cols) * a.tile, (i // cols) * int(a.tile * 1.68)
            sheet.paste(im, (x, y))
            dr.text((x + 4, y + 4), f"{i * a.every:.0f}s", fill=(255, 255, 0))
        os.makedirs(os.path.dirname(a.sheet), exist_ok=True)
        sheet.save(a.sheet, quality=88)

    print(f"{'t':>5} {'elix':>5} {'our':>5} {'their':>6} {'enemies':>7} {'threats':>7}  hand")
    for r in rows:
        if "err" in r:
            print(f"{r['t']:5.0f}  read error: {r['err']}")
            continue
        print(f"{r['t']:5.0f} {str(r['elixir']):>5} {r['our_bars']:5} {r['their_bars']:6} "
              f"{r['enemies']:7} {r['threats']:7}  {','.join(x for x in r['hand'] if x)[:28]}")
    out = a.sheet.replace(".jpg", ".json")
    json.dump(rows, open(out, "w"), indent=1)
    print(f"\ncontact sheet: {a.sheet}\ntimeline json: {out}")
    first_zero = next((r for r in rows if r.get("our_bars") == 0), None)
    if first_zero:
        print(f"our towers reached zero at ~{first_zero['t']:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
