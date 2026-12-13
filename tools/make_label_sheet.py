"""Build a labelling sheet: N hand tiles, numbered, with model proposals to correct rather than fill from scratch.

Why this shape: the audits proved that seven of eight cards cannot be distinguished from cost and timing alone, so a
human seed is the only way to break same-cost ambiguity. Correcting a proposal is much faster than naming from
nothing, so each tile carries both readers' guesses, even though both are weak - a wrong guess still tells the
labeller what the models see.

Outputs
    shots/label_sheet_N.png   pages of 50 tiles (10 x 5), numbered, each captioned "id  matcher / cnn"
    data/label_seed.csv       id, source frame, slot, matcher guess, cnn guess, label (blank = to be filled)

    python tools/make_label_sheet.py --n 200
"""
import argparse
import csv
import glob
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw

from autoplay import cards, cards_hist

LIVE = "/tmp/cra-daily/runs/frames"
VID = os.path.expanduser("~/.hermes/cra/videos")
TILE_W, TILE_H = 120, 137
PER_PAGE = 50
COLS = 10

SLOTS_LIVE = [(256, 1190), (396, 1190), (540, 1190), (676, 1190)]
SLOTS_VID = [(138, 625), (210, 625), (283, 625), (355, 625)]


def live_frames(limit):
    files = sorted(glob.glob(os.path.join(LIVE, "**", "*.jpg"), recursive=True))
    return [(f, np.asarray(Image.open(f).convert("RGB")), SLOTS_LIVE, (70, 62, 34)) for f in files[:limit]
            if np.asarray(Image.open(f).convert("RGB")).shape[:2] == (1340, 800)]


def video_frames(limit, nclips=6, date=None, start=None):
    """Recordings, optionally restricted to one day and a start clock (HHMMSS), so a sheet can target one deck's
    block. A deck is only known from the run log that produced the footage - the recordings do not name it."""
    pat = os.path.join(VID, date or "*", "*_web.mp4")
    clips = sorted(f for f in glob.glob(pat, recursive=True) if start is None or os.path.basename(f) >= start)
    if len(clips) > nclips:                     # spread across the corpus instead of taking one day's head
        step = len(clips) / float(nclips)
        clips = [clips[int(i * step)] for i in range(nclips)]
    clips = clips[:nclips]
    out = []
    for clip in clips:
        with tempfile.TemporaryDirectory() as td:
            for t in (30, 70, 110, 150):
                p = os.path.join(td, "f.png")
                subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", str(t),
                                "-i", clip, "-frames:v", "1", p], capture_output=True)
                if os.path.exists(p):
                    out.append((f"{os.path.basename(clip)}@{t}s", np.asarray(Image.open(p).convert("RGB")),
                                SLOTS_VID, (34, 40, 20)))
    return out[:limit]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--vid-date", default=None, help="YYYY-MM-DD inside ~/.hermes/cra/videos")
    ap.add_argument("--vid-from", default=None, help="HHMMSS filename floor, e.g. 204336 for the Team B block")
    ap.add_argument("--prefix", default="T")
    ap.add_argument("--sources", type=int, default=400, help="source frames to sample (deduped tiles are kept)")
    ap.add_argument("--no-proposals", action="store_true",
                    help="ids only - the matcher is ~30%% accurate, and a wrong guess is worse than none")
    ap.add_argument("--deck", default=None, help="deck key in data/decks.json; its 8 names are printed for the labels")
    a = ap.parse_args()

    if a.vid_date:
        src = video_frames(a.n, nclips=12, date=a.vid_date, start=a.vid_from)
    else:
        src = (video_frames(a.n, nclips=a.sources, date=a.vid_date, start=a.vid_from)
           if a.vid_date or not glob.glob(os.path.join(LIVE, "**", "*.jpg"), recursive=True)
           else live_frames(a.sources))
    if not src:
        raise SystemExit("no frames available - run a dumped block or check ~/.hermes/cra/videos")
    print(f"{len(src)} source frames")

    deck = Image.open("autoplay/deck1.png").convert("RGB")
    if a.deck:
        import json
        d = json.load(open("data/decks.json"))["decks"][a.deck]["cards"]
        names = d
        # Proposals need templates for THESE cards. If the requested deck is the one the bot currently runs, the
        # templates apply; otherwise there is nothing honest to suggest, so the overlay stays blank.
        if set(d) == {n for n, _, _, _ in cards.DECK}:
            tpl = [cards_hist._template_features(n, deck, c, r) for n, _, c, r in cards.DECK]
        else:
            tpl = None
    else:
        tpl = [cards_hist._template_features(n, deck, c, r) for n, _, c, r in cards.DECK]
        names = [n for n, _, _, _ in cards.DECK]

    rows, tiles, seen = [], [], set()
    for fname, img, slots, (hw, top, bot) in src:
        for i, (cx, cy) in enumerate(slots):
            if len(tiles) >= a.n:
                break
            tile = img[cy - top:cy + bot, cx - hw:cx + hw]
            if tile.size == 0:
                continue
            im = Image.fromarray(tile).convert("RGB")
            # Consecutive frames of one match repeat the same hand, so a naive sheet fills up with duplicates: the
            # first 200 tiles held whole runs of the identical card. Hash an 8x8 grey thumbnail and skip repeats.
            h = im.convert("L").resize((8, 8)).tobytes()
            if h in seen:
                continue
            seen.add(h)
            if tpl is None or a.no_proposals:
                # No template set for this deck, so no proposal is shown. Printing a fake 'guess' here would be
                # worse than printing nothing - a labeller would correct toward it.
                order = None
            else:
                q = cards_hist._art_features(im)
                scores = [cards_hist._feature_score(q, t) for t in tpl]
                order = np.argsort(scores)[::-1]
            rows.append({"id": f"{a.prefix}{len(tiles):03d}", "source": os.path.basename(fname), "slot": i + 1,
                         "matcher": "" if order is None else names[int(order[0])],
                         "matcher_2nd": "" if order is None else names[int(order[1])],
                         "label": ""})
            tiles.append(im.resize((TILE_W, TILE_H), Image.LANCZOS))

    os.makedirs("shots", exist_ok=True)
    os.makedirs("data", exist_ok=True)
    pages = 0
    for p0 in range(0, len(tiles), PER_PAGE):
        page = tiles[p0:p0 + PER_PAGE]
        rowsn = (len(page) + COLS - 1) // COLS
        sheet = Image.new("RGB", (COLS * (TILE_W + 8) + 8, rowsn * (TILE_H + 30) + 8), (18, 18, 18))
        d = ImageDraw.Draw(sheet)
        for k, t in enumerate(page):
            r, c = divmod(k, COLS)
            x = 8 + c * (TILE_W + 8)
            y = 8 + r * (TILE_H + 30)
            sheet.paste(t, (x, y))
            meta = rows[p0 + k]
            d.text((x + 2, y + TILE_H + 3), f"{meta['id']} {meta['matcher'][:10]}", fill=(255, 220, 0))
            if meta["matcher_2nd"]:
                d.text((x + 2, y + TILE_H + 14), f"   /2nd {meta['matcher_2nd'][:9]}", fill=(150, 150, 150))
        out = f"shots/label_sheet_{a.prefix}{pages + 1}.png"
        sheet.save(out)
        print("wrote", out, f"({len(page)} tiles)")
        pages += 1

    with open(f"data/label_seed_{'A' if a.prefix == 'T' else a.prefix}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "source", "slot", "matcher", "matcher_2nd", "label"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} tiles -> data/label_seed.csv (fill the 'label' column with the card name)")
    print("cards:", ", ".join(names))


if __name__ == "__main__":
    main()
