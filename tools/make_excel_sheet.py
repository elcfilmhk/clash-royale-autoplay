"""Build an Excel workbook with the tile images embedded, so labelling is click-and-pick.

Each row: tile id, the tile itself, the cost read from the badge (for reference only - it has been unreliable), and a
Label column with a dropdown of the deck's cards. Type or pick a name per row; hand the file back.

    python tools/make_excel_sheet.py --team A
"""
import argparse
import csv
import json
import os

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image

DECK_KEYS = {"A": "spear-giant", "B": "battle-ram-spawn"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--team", required=True, choices=["A", "B"])
    a = ap.parse_args()

    deck = json.load(open("data/decks.json"))["decks"][DECK_KEYS[a.team]]["cards"]
    ids = [r["tile_id"] for r in csv.DictReader(open(f"data/name_{a.team}.csv"))]
    src = f"data/litrec_{a.team}"
    out = f"data/labels_{a.team}.xlsx"

    wb = Workbook()
    ws = wb.active
    ws.title = f"Team {a.team}"
    ws.append(["tile_id", "tile", "label"])
    for c in range(1, 4):
        ws.cell(row=1, column=c).font = Font(bold=True)
        ws.cell(row=1, column=c).fill = PatternFill("solid", fgColor="DDDDDD")

    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 22

    for i, tid in enumerate(ids, start=2):
        ws.cell(row=i, column=1, value=tid).alignment = Alignment(vertical="center")
        path = os.path.join(src, tid + ".png")
        if os.path.exists(path):
            im = Image.open(path).convert("RGB")
            im = im.resize((96, 120))
            tmp = f"/tmp/_xl_{tid}.png"
            im.save(tmp)
            img = XLImage(tmp)
            img.width, img.height = 96, 120
            ws.add_image(img, f"B{i}")
        ws.row_dimensions[i].height = 96

    n = len(ids) + 1
    dv = DataValidation(type="list", formula1='"' + ",".join(deck + ["EMPTY", "OTHER"]) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"C2:C{n}")

    ws2 = wb.create_sheet("names")
    ws2.append(["card", "cost note"])
    costs = {"Goblins": 2, "Spear Goblins": 2, "Archers": 3, "Minions": 3, "Cannon": 3, "Arrows": 3,
             "Fireball": 4, "Mini P.E.K.K.A": 4, "Musketeer": 4, "Battle Ram": 4, "Valkyrie": 4,
             "Giant": 5, "Goblin Hut": 5}
    for c in deck:
        ws2.append([c, costs.get(c, "")])
    ws2.column_dimensions["A"].width = 22

    ws3 = wb.create_sheet("readme")
    for line in [
        [f"Team {a.team}: {len(ids)} tiles, all lit (unaffordable/greyed cards and empty slots are excluded)."],
        ["Fill column C 'label' using the dropdown. Pick the card name you see."],
        ["If a tile is not a card at all, pick EMPTY. If it is a card outside the deck, pick OTHER."],
        ["The cost column on the 'names' sheet is for reference only - the badge reader has been unreliable."],
        ["Save and return the file; nothing else is needed."],
    ]:
        ws3.append(line)
    ws3.column_dimensions["A"].width = 110

    wb.save(out)
    print(f"wrote {out} with {len(ids)} embedded tiles")


if __name__ == "__main__":
    main()
