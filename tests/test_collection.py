import json
from pathlib import Path

from autoplay.cards import load_deck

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
    # decks.json holds every deck as a dict with a `cards` list; two entries were bare lists until 2026-12-08,
    # which broke both this test and tools/capture_deck.py. Accept either shape so the schema cannot rot silently.
    entry = decks["decks"]["current-ladder"]
    ladder = entry["cards"] if isinstance(entry, dict) else entry

    assert len(ladder) == 8
    assert len(set(ladder)) == 8
    assert set(ladder) <= set(collection["cards"])
    assert "Firecracker" not in ladder


def test_battle_ram_bridge_levels_match_owned_cards_and_selectable():
    collection = json.loads((ROOT / "data" / "collection.json").read_text())
    decks = json.loads((ROOT / "data" / "decks.json").read_text())
    deck = decks["decks"]["battle-ram-bridge"]

    assert len(deck["cards"]) == 8
    assert len(set(deck["cards"])) == 8
    assert set(deck["cards"]) <= set(collection["cards"])
    collection_levels = {name: collection["cards"][name]["level"] for name in deck["cards"]}
    assert deck["card_levels"] == collection_levels
    assert deck["card_levels"] == {
        "Battle Ram": 6,
        "Valkyrie": 6,
        "Goblins": 6,
        "Cannon": 6,
        "Musketeer": 6,
        "Archers": 9,          # upgraded in-game 2026-12-09, verified on the card panel
        "Minions": 6,
        "Spear Goblins": 7,    # upgraded in-game 2026-12-09, verified on the card panel
    }

    loaded, name = load_deck("battle-ram-bridge")
    assert name == "battle-ram-bridge"
    assert [card[0] for card in loaded] == deck["cards"]
    assert [card[1] for card in loaded] == [4, 4, 2, 3, 4, 3, 3, 2]
