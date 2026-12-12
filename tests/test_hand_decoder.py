"""Card identity on committed evidence frames.

These frames were captured with the Knight deck (`docs/evidence/hand_decoder/*`), so they are only meaningful
against THAT deck list. Until 2026-12-13 the test read the mutable global `cards.DECK` (sourced from
data/decks.json), so changing the account's equipped deck silently rewrote the expected answer: the decoder dropped
Knight from its candidate set and the same pixels were then "identified" as Musketeer while every test still
passed its own definition of correct.

Pinning the deck here keeps the fixture honest - it asserts "these pixels contain these cards" for a stated deck -
and it no longer breaks when the in-game deck changes.
"""
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from autoplay import cards, cards_hist
from autoplay.senses import Senses


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs" / "evidence" / "hand_decoder"

# The deck the evidence frames were recorded with. Deliberately NOT read from data/decks.json.
KNIGHT_DECK = [("Knight", 3, 0, 0), ("Archers", 3, 1, 0), ("Minions", 3, 2, 0), ("Spear Goblins", 2, 3, 0),
               ("Fireball", 4, 0, 1), ("Giant", 5, 1, 1), ("Mini P.E.K.K.A", 4, 2, 1), ("Musketeer", 4, 3, 1)]


@pytest.fixture(autouse=True)
def _pin_evidence_deck(monkeypatch):
    monkeypatch.setattr(cards, "DECK", KNIGHT_DECK)
    monkeypatch.setattr(cards_hist, "DECK", KNIGHT_DECK)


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


def test_decoder_can_only_name_cards_in_the_configured_deck(monkeypatch):
    """A card absent from the deck list must never be named.

    This is the property that made the stale-deck trap visible: with data/decks.json listing Goblins first, a frame
    holding a Knight could not resolve to Knight, so it resolved to the nearest available card instead. The card
    was never wrongly *identified* - it was silently renamed - which is why the failure looked like a decoder bug.
    """
    img = np.asarray(Image.open(EVIDENCE / "all_affordable.png").convert("RGB"))
    without_knight = [d for d in KNIGHT_DECK if d[0] != "Knight"] + [("Goblins", 2, 0, 0)]
    monkeypatch.setattr(cards, "DECK", without_knight)
    monkeypatch.setattr(cards_hist, "DECK", without_knight)

    names = [c["name"] for c in Senses().read(img)["hand"]]

    assert "Knight" not in names
