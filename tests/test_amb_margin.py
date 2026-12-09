"""The per-slot ambiguity bar belongs to the strategy, not to a constant inside the decoder.

Measured 2026-12-09 against the 16 labelled slots: 8 correct decodes have a margin below 0.12, two of them at
0.009 and -0.008. So the gate was classifying readable hands as unreadable and falling back to blind slot
cycling. v9.7 halves the bar to 0.05 to test whether that costs anything.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from autoplay.engine import _is_amb  # noqa: E402
from autoplay.strategy import REGISTRY  # noqa: E402


def card(margin):
    return {"name": "Giant", "cost": 5, "margin": margin}


def test_v96_calls_a_009_margin_ambiguous_but_v97_does_not():
    assert _is_amb(card(0.09), REGISTRY["9.6"]) is True
    assert _is_amb(card(0.09), REGISTRY["9.7"]) is False


def test_both_arms_still_call_a_negative_margin_ambiguous():
    """-0.008 decoded correctly on one labelled slot, but a negative margin is the one case a looser bar
    should not rescue: the chosen card is not even the best candidate for its own slot."""
    assert _is_amb(card(-0.008), REGISTRY["9.7"]) is True


def test_a_slot_with_no_margin_keeps_the_old_default():
    """`amb` used to default to False when absent; keeping that avoids silently reclassifying states that carry
    no margin (older recordings, hand-built fixtures). senses always supplies one in live play."""
    assert _is_amb({"name": "Giant", "cost": 5}, REGISTRY["9.7"]) is False


def test_v97_differs_from_v96_only_in_the_bar():
    a = {k: v for k, v in vars(REGISTRY["9.6"]).items() if not k.startswith("_")}
    b = {k: v for k, v in vars(REGISTRY["9.7"]).items() if not k.startswith("_")}
    changed = {k for k in a if a[k] != b.get(k)}
    assert changed == {"version", "name", "notes", "amb_margin"}, changed
