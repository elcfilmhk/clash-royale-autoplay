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


def predict(team, ids, src, deck):
    """Two independent guesses per tile, written into the sheet so the owner corrects instead of naming from scratch.

    matcher - the shipping colour/edge/shape score against the card assets
    cnn     - the synthetic-trained classifier, which at least fails differently
    Neither is trusted: they are shown side by side precisely so a disagreement is visible.
    """
    import sys
    sys.path.insert(0, ".")
    import numpy as np
    import torch
    from autoplay import cards_hist
    from PIL import Image as PILImage
    from train_hand_cnn2 import SIZE, Net

    # Templates must come from the TEAM'S deck, not from the deck the bot currently runs: using cards_hist.DECK
    # filled the Team B sheet with Team A names (Archers/Fireball on a battle-ram-spawn sheet).
    def slug(n):
        return n.lower().replace(" ", "-").replace(".", "").replace("\u00e9", "e")

    tpl, names = [], []
    for n in deck:
        path = os.path.join("data/card_assets_150", slug(n) + ".png")
        if not os.path.exists(path):
            continue
        tpl.append(cards_hist._art_features(PILImage.open(path).convert("RGB")))
        names.append(n)

    ck = torch.load("data/hand_cnn2.pt", map_location="cpu")
    classes = ck["classes"]
    net = Net(len(classes))
    net.load_state_dict(ck["state"])
    net.eval()
    # The classifier only knows the deck it was trained on; for any other deck its column stays blank rather than
    # printing a name that cannot be in this deck.
    cnn_usable = all(slug(n) in classes for n in deck)

    matcher, cnn, best = {}, {}, {}
    for tid in ids:
        path = os.path.join(src, tid + ".png")
        if not os.path.exists(path):
            continue
        im = PILImage.open(path).convert("RGB")
        q = cards_hist._art_features(im)
        scores = np.array([cards_hist._feature_score(q, t) for t in tpl])
        order = scores.argsort()[::-1]
        matcher[tid] = names[int(order[0])]
        if not cnn_usable:
            continue
        with torch.no_grad():
            t = np.asarray(im.resize((SIZE, SIZE)), np.float32) / 255.0
            x = torch.from_numpy(t.transpose(2, 0, 1)).unsqueeze(0)
            p = net(x).softmax(1)[0]
        cnn[tid] = classes[int(p.argmax())]
        best[tid] = next((n for n in deck if slug(n) == str(cnn[tid])), cnn[tid])
    if cnn_usable:
        agree = sum(1 for k in matcher if matcher[k] == best.get(k))
        print(f"guesses for {len(matcher)} tiles; matcher and cnn agree on {agree} "
              f"({100 * agree / max(len(matcher), 1):.0f}%)")
        guesses = best
    else:
        print(f"guesses for {len(matcher)} tiles from the matcher only "
              f"(the classifier knows only the spear-giant deck)")
        guesses = matcher
    return guesses, matcher, cnn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--team", required=True, choices=["A", "B"])
    a = ap.parse_args()

    deck = json.load(open("data/decks.json"))["decks"][DECK_KEYS[a.team]]["cards"]
    ids = [r["tile_id"] for r in csv.DictReader(open(f"data/name_{a.team}.csv"))]
    src = f"data/litrec_{a.team}"
    out = f"data/labels_{a.team}.xlsx"

    guesses, matcher, cnn = predict(a.team, ids, src, deck) if True else ({}, {}, {})
    wb = Workbook()
    ws = wb.active
    ws.title = f"Team {a.team}"
    ws.append(["tile_id", "tile", "label (prefilled guess - correct it)", "matcher", "cnn"])
    for c in range(1, 6):
        ws.cell(row=1, column=c).font = Font(bold=True)
        ws.cell(row=1, column=c).fill = PatternFill("solid", fgColor="DDDDDD")

    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 30
    ws.column_dimensions["D"].width = 18
    ws.column_dimensions["E"].width = 18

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
        ws.cell(row=i, column=3, value=guesses.get(tid, ""))
        ws.cell(row=i, column=4, value=matcher.get(tid, ""))
        ws.cell(row=i, column=5, value=cnn.get(tid, ""))

    n = len(ids) + 1
    dv = DataValidation(type="list", formula1='"' + ",".join(deck + ["EMPTY", "OTHER"]) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"C2:C{n}")
    dv2 = DataValidation(type="list", formula1='"' + ",".join(deck + ["EMPTY", "OTHER"]) + '"', allow_blank=True)
    ws.add_data_validation(dv2)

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
