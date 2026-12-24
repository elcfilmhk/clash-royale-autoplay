"""Second opinion on every labelling-sheet tile, from the local vision model.

The sheets exist because automated labelling failed; this does not replace the human label, it gives the labeller a
second opinion and flags where the shipping matcher and the model disagree - those are the tiles worth a careful look.

Tiles are cropped from the sheet pages themselves (deterministic grid), so the id in the CSV is the id on the image.

    python tools/llm_label_tiles.py --csv data/label_seed_A.csv --deck spear-giant --sheets shots/label_sheet_{1,2,3,4}.png
"""
import argparse
import base64
import csv
import io
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import requests
from PIL import Image

HUB = "http://127.0.0.1:9010/v1/chat/completions"
MODEL = "OpenUncensored/Qwen4-35B-A3B-Uncensored-GGUF:Q4_K_M"
COLS, PER_PAGE = 10, 50
TILE_W, TILE_H = 120, 137
PAD, ROW_H = 8, TILE_H + 30


def crop_tile(page, idx):
    r, c = divmod(idx, COLS)
    x, y = PAD + c * (TILE_W + 8), PAD + r * ROW_H
    return page.crop((x, y, x + TILE_W, y + TILE_H))


def ask(img, cards):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    prompt = ("This is one card tile from a Clash Royale hand. Answer with exactly one name from this list, "
              "and nothing else: " + ", ".join(cards) + ". If the tile is empty (a plain background with a "
              "crown watermark, no character art), answer EMPTY.")
    body = {"model": MODEL, "temperature": 0, "max_tokens": 12,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}]}]}
    r = requests.post(HUB, json=body, timeout=180)
    r.raise_for_status()
    txt = r.json()["choices"][0]["message"]["content"].strip()
    txt = txt.replace("*", "").strip().strip(".").strip()
    for c in cards + ["EMPTY"]:
        if c.lower() in txt.lower():
            return c
    return txt[:24]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--deck", required=True)
    ap.add_argument("--sheets", required=True, nargs="+")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()

    cards = json.load(open("data/decks.json"))["decks"][a.deck]["cards"]
    rows = list(csv.DictReader(open(a.csv)))
    all_rows = rows
    pages = [Image.open(p).convert("RGB") for p in a.sheets]
    if a.limit:
        rows = rows[:a.limit]        # --limit only processes a prefix; every row is still written back

    def job(i_row):
        i, row = i_row
        page = pages[i // PER_PAGE]
        img = crop_tile(page, i % PER_PAGE)
        try:
            return i, ask(img, cards)
        except Exception as e:
            return i, f"ERR {type(e).__name__}"

    out = {}
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for n, (i, name) in enumerate(ex.map(job, list(enumerate(rows))), 1):
            out[i] = name
            if n % 10 == 0:
                print(f"  {n}/{len(rows)}", flush=True)

    agree = disagree = 0
    for i, row in enumerate(all_rows):
        if i in out:
            row["llm"] = out[i]
        if row.get("matcher") and row["matcher"] in cards:
            if row["llm"] == row["matcher"]:
                agree += 1
            else:
                disagree += 1
    fields = list(all_rows[0].keys())
    with open(a.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(all_rows)

    print(f"wrote {a.csv} with an 'llm' column")
    if agree + disagree:
        print(f"matcher vs llm: agree {agree}, disagree {disagree} "
              f"({100 * agree / (agree + disagree):.0f}% agreement)")
    from collections import Counter
    print("llm distribution:", Counter(r["llm"] for r in rows).most_common())


if __name__ == "__main__":
    main()
