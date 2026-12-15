"""Open-vocabulary hand matching + deck discovery for the random-deck campaign.

The campaign gives a different deck every stage and has no deck screen: every hand card is pure art.  The
old matcher built templates only from the fixed 8-card ladder deck, so any campaign hand forced every card
into that 8-card vocabulary (and logged LOW-CONF).  These tests pin the replacement:

  * templates for all 120 shipped card assets, and Senses(deck_names=[...]) without breaking the fixed path;
  * injective assignment over a 120-card vocabulary (the 8-card enumeration is 197M permutations);
  * deck discovery over a handful of frames, with a margin-calibrated confidence;
  * one test against the archived battle-frame catalogue in runs/frames (skipped if the archive is absent).

Evidence for the confidence bar: on docs/evidence/hand_decoder (16 labelled slots) open-vocab top-1 is
12/16 = 75% raw; accepted reads at margin >= 0.02 are 12/12 correct, confident reads (margin >= 0.05) are
11/11 correct, and all four wrong slots (dimmed cards) sit below 0.02.
"""
import glob
import itertools
import os
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from autoplay import cards, cards_hist, deck_discovery
from autoplay.senses import Senses

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs" / "evidence" / "hand_decoder"
RUN_FRAMES = ROOT / "runs" / "frames"

# The archived runs were recorded with the fixed ladder deck (same deck as tests/test_hand_decoder.py).
ARCHIVED_DECK = {"Giant", "Knight", "Musketeer", "Mini P.E.K.K.A", "Archers", "Spear Goblins", "Minions",
                 "Fireball"}
KNIGHT_DECK = [("Knight", 3, 0, 0), ("Archers", 3, 1, 0), ("Minions", 3, 2, 0), ("Spear Goblins", 2, 3, 0),
               ("Fireball", 4, 0, 1), ("Giant", 5, 1, 1), ("Mini P.E.K.K.A", 4, 2, 1), ("Musketeer", 4, 3, 1)]
LABELLED_DECK = ["Giant", "Minions", "Fireball", "Knight", "Musketeer", "Spear Goblins", "Archers",
                 "Mini P.E.K.K.A"]


# ---------------------------------------------------------------- templates / names

def test_build_art_from_covers_all_120_assets():
    tpl = cards_hist.build_art_from()
    assert len(tpl) == 120
    names = [t[0] for t in tpl]
    assert len(set(names)) == 120
    for name, cost, feats in tpl:
        assert isinstance(name, str) and name
        assert isinstance(cost, int) and cost > 0, (name, cost)
        assert len(feats) == 4


def test_build_art_from_accepts_slugs_display_names_and_costs():
    tpl = cards_hist.build_art_from(["skeleton-army", "Mini P.E.K.K.A", "the-log"], costs={"The Log": 2})
    assert [t[0] for t in tpl] == ["Skeleton Army", "Mini P.E.K.K.A", "The Log"]
    assert [t[1] for t in tpl] == [cards.COST["Skeleton Army"], cards.COST["Mini P.E.K.K.A"], 2]
    assert cards_hist.card_display_name("skeleton-army") == "Skeleton Army"
    assert cards_hist.card_display_name("mini-pekka") == "Mini P.E.K.K.A"
    with pytest.raises(ValueError, match="no card asset"):
        cards_hist.build_art_from(["not-a-real-card"])


def test_synthetic_features_self_match_beats_other_cards():
    def feat(idx, n=8):
        colour = np.zeros(8, np.float32); colour[idx] = 1.0
        lum = np.zeros(8, np.float32); lum[idx] = 1.0
        grad = np.zeros(8, np.float32); grad[idx] = 1.0
        pixels = np.full((4, 4), -1.0 if idx == 0 else 1.0, np.float32)
        return colour, lum, grad, pixels

    a, b = feat(0), feat(1)
    assert cards_hist._feature_score(a, a) == pytest.approx(1.0)
    assert cards_hist._feature_score(a, b) == pytest.approx(-0.25 + 0.0)


# ---------------------------------------------------------------- assignment

def test_assign_open_vocab_is_exact_and_never_repeats_a_card():
    rng = np.random.default_rng(11)
    S = rng.random((4, 14), dtype=np.float32)
    idx, total, second = cards_hist.assign(S)
    assert len(set(idx)) == 4
    assert total == pytest.approx(float(S[np.arange(4), idx].sum()))

    # brute force over 14P4 = 24024 permutations: the Hungarian path must agree, including runner-up.
    scores = [float(sum(S[i, j] for i, j in enumerate(perm))) for perm in itertools.permutations(range(14), 4)]
    scores.sort(reverse=True)
    assert total == pytest.approx(scores[0])
    assert second == pytest.approx(scores[1])

    # A single card dominating every slot must still produce four DISTINCT cards (injective assignment).
    S2 = np.zeros((4, 20), np.float32)
    S2[:, 7] = 1.0
    S2[:, 3] = 0.9
    S2[:, 5] = 0.8
    S2[:, 9] = 0.7
    idx2, _, _ = cards_hist.assign(S2)
    assert sorted(idx2) == [3, 5, 7, 9]


# ---------------------------------------------------------------- Senses open vocabulary

def test_senses_accepts_explicit_deck_names_open_vocab(monkeypatch):
    img = np.asarray(Image.open(EVIDENCE / "all_affordable.png").convert("RGB"))
    expected = ["Giant", "Minions", "Fireball", "Knight"]

    # Pin the fixed-path deck: data/decks.json is mutable, as tests/test_hand_decoder.py also notes.
    monkeypatch.setattr(cards, "DECK", KNIGHT_DECK)
    monkeypatch.setattr(cards_hist, "DECK", KNIGHT_DECK)
    fixed = Senses()
    assert [c["name"] for c in fixed.read(img)["hand"]] == expected

    explicit = Senses(deck_names=cards_hist.available_card_slugs())
    assert [c["name"] for c in explicit.read(img)["hand"]] == expected

    small = Senses(deck_names=LABELLED_DECK)
    assert [c["name"] for c in small.read(img)["hand"]] == expected


def test_open_vocab_senses_can_name_cards_outside_the_ladder_deck():
    """The whole point of the campaign path: a card not in data/decks.json must be nameable."""
    img = np.asarray(Image.open(EVIDENCE / "mixed.png").convert("RGB"))
    names = [c["name"] for c in Senses(deck_names=cards_hist.available_card_slugs()).read(img)["hand"]]
    assert names == ["Giant", "Minions", "Knight", "Mini P.E.K.K.A"]


# ---------------------------------------------------------------- deck discovery

def test_discovery_on_labelled_frames_accumulates_the_whole_deck():
    labels = ["all_affordable.png", "mixed.png", "low_grey.png", "one_ready.png"]
    frames = [EVIDENCE / f for f in labels]
    res = deck_discovery.discover_deck(frames, top_k=8)

    assert res["frames"] == 4
    assert res["observations"] == 12
    assert res["rejected"] == 4
    assert {c["name"] for c in res["cards"]} == set(LABELLED_DECK)
    giant = next(c for c in res["cards"] if c["name"] == "Giant")
    assert giant["votes"] == 2 and giant["confidence"] == 1.0
    # 11 of the 12 accepted sightings were above the 0.05 margin bar
    assert res["confidence"] == pytest.approx(round(11 / 12, 3))
    assert res["mean_margin"] >= 0.08
    assert all(len(pf["cards"]) <= 4 for pf in res["per_frame"])


def test_frames_until_distinct_needs_one_frame_on_the_labelled_cases():
    frames = [EVIDENCE / "all_affordable.png", EVIDENCE / "mixed.png"]
    n, names = deck_discovery.frames_until_distinct(frames, k=4)
    assert n == 1
    assert len(names) >= 4


@pytest.mark.skipif(not RUN_FRAMES.exists(), reason="archived run frames not present")
def test_discovery_against_archived_run_catalogue():
    """Real battle frames from one archived match: the deck comes out in a handful of frames."""
    run_dirs = sorted(p for p in RUN_FRAMES.iterdir() if p.is_dir())
    assert run_dirs, "runs/frames has no run directories"
    run_dir = next((p for p in run_dirs if p.name == "000003"), run_dirs[0])
    files = sorted(run_dir.glob("*.jpg"))[:5]
    assert len(files) == 5

    res = deck_discovery.discover_deck(files, top_k=8)
    assert res["frames"] == 5
    assert res["observations"] > 0
    assert len(res["cards"]) >= 4
    # every confident (margin >= 0.05) sighting in these frames belongs to the recorded ladder deck
    confident = [c["name"] for c in res["cards"] if c["confident_votes"]]
    assert confident, "no confident card sightings in the first 5 frames"
    assert set(confident) <= ARCHIVED_DECK, confident

    n, names = deck_discovery.frames_until_distinct(files, k=4)
    assert n is not None and n >= 1
    assert len(names) >= 4
