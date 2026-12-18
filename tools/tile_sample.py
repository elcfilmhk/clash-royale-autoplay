"""Eight random sheet tiles at full size, for a by-eye check that each is a complete card face."""
import csv
import random

from PIL import Image, ImageDraw

COLS, PER_PAGE, TILE_W, TILE_H, PAD, ROW_H = 10, 50, 120, 137, 8, 167
rows = list(csv.DictReader(open("data/label_seed_A.csv")))
pages = [Image.open(f"shots/label_sheet_T{i}.png").convert("RGB") for i in (1, 2, 3)]
random.seed(7)
pick = sorted(random.sample(range(len(rows)), 8))
sheet = Image.new("RGB", (8 * 130, TILE_H + 24), (18, 18, 18))
d = ImageDraw.Draw(sheet)
for k, i in enumerate(pick):
    r, c = divmod(i % PER_PAGE, COLS)
    x, y = PAD + c * (TILE_W + 8), PAD + r * ROW_H
    sheet.paste(pages[i // PER_PAGE].crop((x, y, x + TILE_W, y + TILE_H)), (k * 130 + 5, 4))
    d.text((k * 130 + 5, TILE_H + 8), rows[i]["id"], fill=(255, 220, 0))
sheet.save("shots/tile_sample.png")
print("picked", [rows[i]["id"] for i in pick])
