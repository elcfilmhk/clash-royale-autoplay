"""Slot accuracy must be MEASURED, not quoted.

The review's complaint was that "53/54" was repeated while no fixture existed. This pins the number we can
actually defend: 16 labelled slots across the four saved battle frames.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from tools.eval_hand_accuracy import evaluate  # noqa: E402


def test_slot_accuracy_on_the_labelled_frames():
    r = evaluate()
    assert r["total"] == 16, "the fixture size changed - update the claim in the docstring"
    misses = [s for s in r["slots"] if not s["ok"]]
    assert r["accuracy"] == 1.0, misses


def test_some_correct_slots_have_margins_below_the_amb_threshold():
    """8 of 16 labelled slots decode correctly with margin < 0.12, the per-slot `amb` bar.

    So the gate calls them ambiguous while the decoder is right: it is conservative, not broken. Recorded here
    because it is the opposite of what the confidence numbers were used to argue.
    """
    r = evaluate()
    low_but_right = [s for s in r["slots"] if s["ok"] and isinstance(s["margin"], (int, float)) and s["margin"] < 0.12]
    assert len(low_but_right) >= 6, [s["margin"] for s in low_but_right]
