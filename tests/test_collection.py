import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_collection_deck_snapshots_agree():
    collection = json.loads((ROOT / "data" / "collection.json").read_text())
    decks = json.loads((ROOT / "data" / "decks.json").read_text())
    cards = collection["cards"]

    assert collection["owned_count"].startswith("19/124")
    assert len(cards) == 19
    assert set(cards) == set(decks["owned"])
    assert {name: data["level"] for name, data in cards.items()} == decks["levels"]
    assert all(data["copies"] for data in cards.values())


def test_current_ladder_deck_is_owned_and_complete():
    collection = json.loads((ROOT / "data" / "collection.json").read_text())
    decks = json.loads((ROOT / "data" / "decks.json").read_text())
    ladder = decks["decks"]["current-ladder"]

    assert len(ladder) == 8
    assert len(set(ladder)) == 8
    assert set(ladder) <= set(collection["cards"])
    assert "Firecracker" not in ladder
