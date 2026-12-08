from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from autoplay.senses import Senses


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs" / "evidence" / "hand_decoder"


@pytest.mark.parametrize(
    ("frame", "expected"),
    [
        ("all_affordable.png", ["Giant", "Minions", "Fireball", "Knight"]),
        ("one_ready.png", ["Giant", "Musketeer", "Spear Goblins", "Archers"]),
        ("low_grey.png", ["Giant", "Musketeer", "Spear Goblins", "Archers"]),
        ("mixed.png", ["Giant", "Minions", "Knight", "Mini P.E.K.K.A"]),
    ],
)
def test_hand_decoder_identifies_live_battle_cards(frame, expected):
    img = np.asarray(Image.open(EVIDENCE / frame).convert("RGB"))
    senses = Senses()

    state = senses.read(img)

    assert [card["name"] for card in state["hand"]] == expected


def test_hand_decoder_reports_one_ready_card_when_elixir_is_low():
    img = np.asarray(Image.open(EVIDENCE / "one_ready.png").convert("RGB"))
    senses = Senses()

    state = senses.read(img)

    assert sum(card["ready"] for card in state["hand"]) == 1


def test_hand_scores_separate_real_cards_from_scrambled_art():
    img = np.asarray(Image.open(EVIDENCE / "all_affordable.png").convert("RGB"))
    senses = Senses()
    state = senses.read(img)
    real_score, real_gap = senses.hand_score, senses.hand_gap
    assert [card["name"] for card in state["hand"]] == ["Giant", "Minions", "Fireball", "Knight"]

    rng = np.random.default_rng(7)
    scrambled = img.copy()
    for cx, _ in [(256, 1190), (396, 1190), (540, 1190), (676, 1190)]:
        card = Image.fromarray(img[1112:1268, cx - 68:cx + 68])
        resized = np.asarray(card.resize((64, 64), Image.Resampling.BILINEAR))
        blocks = [resized[y:y + 16, x:x + 16].copy() for y in range(0, 64, 16) for x in range(0, 64, 16)]
        mixed = np.empty_like(resized)
        for dst, src in enumerate(rng.permutation(len(blocks))):
            y, x = divmod(dst, 4)
            mixed[y * 16:(y + 1) * 16, x * 16:(x + 1) * 16] = blocks[src]
        scrambled[1112:1268, cx - 68:cx + 68] = np.asarray(
            Image.fromarray(mixed).resize((136, 156), Image.Resampling.BILINEAR)
        )

    senses.read(scrambled)
    scrambled_gap = senses.hand_gap

    assert real_gap > scrambled_gap + 0.25
    assert real_score > senses.hand_score + 0.4
