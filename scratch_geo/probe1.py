
import csv, os, numpy as np
from PIL import Image
COLS, PER_PAGE, TILE_W, TILE_H, PAD, ROW_H = 10, 50, 120, 137, 8, 167
def load(csv_path, pages):
    rows = list(csv.DictReader(open(csv_path)))
    imgs = [Image.open(p).convert("RGB") for p in pages]
    out=[]
    for i in range(len(rows)):
        r,c = divmod(i % PER_PAGE, COLS)
        x,y = PAD + c*(TILE_W+8), PAD + r*ROW_H
        out.append(imgs[i//PER_PAGE].crop((x,y,x+TILE_W,y+TILE_H)))
    return rows, out
rows,tiles = load("data/label_seed_A.csv", ["shots/label_sheet_T1.png","shots/label_sheet_T2.png","shots/label_sheet_T3.png"])
print(len(rows), len(tiles))
# montage of 8 tiles
m = Image.new("RGB",(TILE_W*8, TILE_H),(20,20,20))
for k in range(8): m.paste(tiles[k].resize((TILE_W,TILE_H)),(k*TILE_W,0))
m = m.resize((TILE_W*8*2,TILE_H*2), Image.NEAREST)
m.save("scratch_geo/tiles_sample.png")
# asset montage
import json
cards = json.load(open("data/decks.json"))["decks"]["spear-giant"]["cards"]
slugs = [c.lower().replace(" ","-").replace(".","").replace("é","e") for c in cards]
am = Image.new("RGB",(150*8,180),(20,20,20))
for k,s in enumerate(slugs):
    im = Image.open(f"data/card_assets_150/{s}.png").convert("RGB")
    am.paste(im,(k*150,0))
am.save("scratch_geo/assets_sample.png")
print(slugs)
