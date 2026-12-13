"""Unit tests for the hand-tile CNN and its dataset plumbing.

These cover the parts where a silent mistake produces a confident, wrong number: the match-level split (tiles of one
hand must never straddle train/test), the class weighting (a skewed label set collapses to the majority class without
it), and the data contract (tile shape, label range, augmentation staying in range).

No device, no ladder, no torch training loop longer than a forward pass.
"""
import csv

import numpy as np
import pytest
import torch
from PIL import Image

from tools.train_hand_cnn import (CARDS, SIZE, Net, Tiles, class_weights, majority_baseline, read_index,
                                  split_by_clip)


def _rows(clips=("a", "b", "c", "d", "e"), cards=("Goblins", "Minions")):
    return [{"path": "x", "card": cards[i % len(cards)], "cost": 2, "slot": 0, "t": 1.0, "diff": 1.0, "clip": c}
            for i, c in enumerate(clips * 3)]


def test_net_output_shape_matches_deck_size():
    net = Net()
    out = net(torch.zeros(2, 3, SIZE, SIZE))
    assert out.shape == (2, len(CARDS))
    assert len(CARDS) == 8


def test_split_by_clip_never_puts_one_match_on_both_sides():
    rows = _rows()
    train, test, hold = split_by_clip(rows)
    assert hold
    assert not ({r["clip"] for r in train} & {r["clip"] for r in test})
    assert len(train) + len(test) == len(rows)


def test_split_is_deterministic():
    rows = _rows()
    a = split_by_clip(rows)
    b = split_by_clip(rows)
    assert [r["path"] + r["clip"] for r in a[1]] == [r["path"] + r["clip"] for r in b[1]]


def test_class_weights_are_inverse_frequency():
    rows = _rows(cards=("Goblins",)) + [{"path": "x", "card": "Minions", "cost": 3, "slot": 0, "t": 1.0,
                                          "diff": 1.0, "clip": "z"}]
    w = class_weights(rows)
    g, m = CARDS.index("Goblins"), CARDS.index("Minions")
    assert w[m] > w[g], "the rare card must carry the larger weight"
    assert float(w[g]) > 0


def test_class_weights_zero_for_absent_cards():
    w = class_weights(_rows(cards=("Goblins",)))
    assert float(w[CARDS.index("Fireball")]) == 0.0


def test_majority_baseline_is_the_share_of_the_commonest_card():
    rows = _rows(cards=("Goblins",)) + [{"path": "x", "card": "Minions", "cost": 3, "slot": 0, "t": 1.0,
                                          "diff": 1.0, "clip": "z"}]
    assert 0.5 < majority_baseline(rows) < 1.0
    assert majority_baseline([]) == 0.0


def test_tile_dataset_contract(tmp_path):
    p = tmp_path / "t.jpg"
    Image.fromarray(np.full((90, 120, 3), 128, dtype=np.uint8)).save(p)
    ds = Tiles([{"path": str(p), "card": "Goblins", "cost": 2, "slot": 0, "t": 1, "diff": 1, "clip": "c"}])
    x, y = ds[0]
    assert x.shape == (3, SIZE, SIZE)
    assert float(x.min()) >= 0.0 and float(x.max()) <= 1.0
    assert 0 <= y < len(CARDS)


def test_augmented_tiles_stay_in_range(tmp_path):
    p = tmp_path / "t.jpg"
    Image.fromarray(np.random.randint(0, 255, (90, 120, 3), dtype=np.uint8)).save(p)
    row = {"path": str(p), "card": "Minions", "cost": 3, "slot": 0, "t": 1, "diff": 1, "clip": "c"}
    ds = Tiles([row], train=True)
    for _ in range(5):
        x, _ = ds[0]
        assert float(x.min()) >= 0.0 and float(x.max()) <= 1.0


def test_read_index_drops_cards_outside_the_deck(tmp_path):
    idx = tmp_path / "index.csv"
    with open(idx, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["path", "card", "cost", "slot", "t", "diff", "clip"])
        w.writeheader()
        w.writerow({"path": "a", "card": "Goblins", "cost": 2, "slot": 0, "t": 1, "diff": 1, "clip": "c"})
        w.writerow({"path": "b", "card": "Wizard", "cost": 5, "slot": 0, "t": 1, "diff": 1, "clip": "c"})
    rows = read_index(str(idx))
    assert [r["card"] for r in rows] == ["Goblins"]


def test_single_clip_leaves_no_test_match():
    """With one match there is nothing honest to hold out - the split must say so instead of pretending."""
    _train, test, hold = split_by_clip(_rows(clips=("only",)))
    assert hold == {"only"}
    assert test and not _train
