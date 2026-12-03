# Deck library — saved combos, and how switching works

The account owns **10 of 123 cards**, so every combo is built from that pool (`data/collection.json`). Combos live
in **`data/decks.json`**; the tool that validates and lists them is `tools/deck_library.py`.

## The combos

| id | avg elixir | plan | when to use |
|---|---|---|---|
| **current-ladder** | 3.62 | the deck actually equipped: Knight · Archers · Minions · Arrows · Fireball · Giant · Mini P.E.K.K.A · Musketeer | **default** — card templates are cropped from this deck's screenshot |
| giant-beatdown | 3.50 | Giant + Musketeer + Mini P.E.K.K.A, Archers/Goblins/Minions cycling | when the ladder goal is crowns and the opponent cannot answer a tank |
| counter-push | 3.25 | no Giant: defend with Knight + Musketeer, push the survivor | when the opponent out-levels us and a Giant would just feed their defence |
| spawner-siege | 3.88 | Goblin Hut chips one lane, Giant the other | experiment — one series, compared against current-ladder |
| air-defence | 3.25 | maximum air coverage (Archers · Minions · Musketeer · Arrows) | only after two straight losses to air decks in one session |

Every combo is validated to be **8 distinct cards, all owned**: `python tools/deck_library.py --check` exits
non-zero if a combo references a card the account does not have — the exact failure that had the engine playing
Firecracker and Valkyrie, neither of which is owned.

## Switching a deck — three steps, in this order

```bash
# 1. change the deck in the game (Cards -> 牌組), then
python tools/capture_deck.py --write     # captures the deck screen, names all 8 by art matching,
                                         # rewrites autoplay/deck1.png (card templates)
# 2. point the bot at the matching combo
python -m autoplay --version v6.3 --deck current-ladder --matches 5 --attended
```

**Why the capture is mandatory:** `autoplay/cards.py` builds its card templates by cropping the deck screen
screenshot (`autoplay/deck1.png`). Those crops are positional, so a screenshot of an old deck silently mislabels
every hand slot — which is how the engine came to believe it was holding Firecracker and Valkyrie. `capture_deck`
prints the eight names it read plus any saved combo they match, so a mismatch is visible before a match starts.

## Checking a combo without the device

```bash
python tools/deck_library.py                  # list all: avg elixir, level range, title
python tools/deck_library.py --deck counter-push
python tools/deck_library.py --export counter-push   # cards.py DECK literal
```

## What is still wrong upstream

Card identity is positional, not content-based. The real fix is to identify hand slots by matching their art
(`tools/match_cards.py`) instead of cropping a fixed screenshot; that makes the bot deck-agnostic and removes the
capture step entirely. Until then, capture after every deck change.
