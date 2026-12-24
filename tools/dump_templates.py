"""Render the actual template images the matcher compares against, captioned with the card it believes they are.

If a caption does not match the art, every proposal is systematically wrong - and the strategy taps slots believing
they hold a different card. Templates come from data/card_assets_150/<slug>.png; the deck-tile fallback only fires
when an asset is missing.
"""
from PIL import Image, ImageDraw

from autoplay import cards, cards_hist

sheet = Image.new("RGB", (8 * 110, 145), (20, 20, 20))
d = ImageDraw.Draw(sheet)
for i, (n, cost, col, row) in enumerate(cards.DECK):
    p = f"{cards_hist.ASSET_DIR}/{cards_hist._asset_slug(n)}.png"
    art = Image.open(p).convert("RGB").resize((96, 104))
    sheet.paste(art, (i * 110 + 7, 6))
    d.text((i * 110 + 7, 116), n[:12], fill=(255, 220, 0))
    d.text((i * 110 + 7, 128), f"cost {cost}", fill=(150, 150, 150))
sheet.save("shots/tpl_check.png")
print("wrote shots/tpl_check.png from", cards_hist.ASSET_DIR)
