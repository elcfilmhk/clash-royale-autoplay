"""Side-by-side of the two goblin assets at full size - a suspected swap would misdirect every play."""
from PIL import Image, ImageDraw

pairs = [("goblins.png", "Goblins (cost 2)"), ("spear-goblins.png", "Spear Goblins (cost 2)"),
         ("minions.png", "Minions (cost 3)"), ("archers.png", "Archers (cost 3)")]
sheet = Image.new("RGB", (4 * 260, 300), (18, 18, 18))
d = ImageDraw.Draw(sheet)
for i, (f, cap) in enumerate(pairs):
    im = Image.open(f"data/card_assets_150/{f}").convert("RGB").resize((240, 240))
    sheet.paste(im, (i * 260 + 10, 10))
    d.text((i * 260 + 10, 258), cap, fill=(255, 220, 0))
sheet.save("shots/asset_check.png")
print("wrote shots/asset_check.png")
