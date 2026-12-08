"""The low-confidence gate must measure identity, not elixir.

Review finding (2026-12-08): `hand_gap` summed four per-slot margins and compared that sum to one constant.
Measured on 12 frames it separated perfectly by how many cards were AFFORDABLE:

    4 playable : 0.286 0.520 0.550 0.596 0.599 0.663 0.753   gate fires 0/7
    1 playable : 0.023 0.077 0.121                           gate fires 3/3

So the reported "low-confidence %" was partly an elixir statistic, and a richer economy would have
"improved" it with no perception change. `hand_gap_mode="mean"` divides by the playable count so the same
per-slot margins give the same decision regardless of elixir.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from autoplay.engine import _hand_gap, _hand_gap_floor  # noqa: E402
from autoplay.strategy import REGISTRY  # noqa: E402


class _S:
    def __init__(self, mode="mean", floor=0.15):
        self.hand_gap_mode = mode
        self.hand_gap_floor = floor


def cards(*margins):
    return [{"name": f"c{i}", "cost": 3, "margin": m, "amb": m < 0.12} for i, m in enumerate(margins)]


def test_mean_gap_is_scale_invariant():
    """One playable card at 0.20 and four at 0.20 must look the same to the gate."""
    one = _hand_gap(cards(0.20), _S())
    four = _hand_gap(cards(0.20, 0.20, 0.20, 0.20), _S())
    assert abs(one - four) < 1e-9


def test_sum_mode_reproduces_the_old_confound():
    """The old formula calls four weak margins (0.05 each) confident because they add to 0.20.

    Each of those slots is genuinely ambiguous (margin < 0.12), which is the bug: a poor hand reads as sure.
    """
    assert _hand_gap(cards(0.05, 0.05, 0.05, 0.05), _S(mode="sum")) == 0.2
    assert _hand_gap(cards(0.05, 0.05, 0.05, 0.05), _S(mode="mean")) == 0.05


def test_mean_mode_is_the_shipped_default():
    assert REGISTRY["9.4"].hand_gap_mode == "mean"


def test_mean_floor_matches_the_per_slot_amb_threshold():
    """A mean margin below the per-slot `amb` threshold (0.12) must count as unreadable."""
    assert _hand_gap_floor(_S(mode="mean")) == 0.12
    assert _hand_gap_floor(_S(mode="sum")) == 0.15


def test_trophy_delta_is_bounded_at_write_time():
    """`+7481` and `-2895` reached results.jsonl: cup counts read off the VS banner, not deltas.

    A single match cannot move the rating by more than 100, so a larger number must be stored as None rather
    than becoming a permanent record. This mirrors the bound already applied in opp_tier.
    """
    import autoplay.runner as runner
    import inspect
    src = inspect.getsource(runner.Runner.read_result)
    assert "> 100" in src or "abs(" in src, "read_result no longer bounds the trophy delta"


def test_v95_is_a_registered_experiment_arm():
    """v9.5 exists only as an experiment: it disables counterpush, and must not become the default."""
    v95 = REGISTRY["9.5"]
    assert v95.counterpush is False
    assert v95.name == "no-support"


def test_next_card_preview_is_read_from_the_same_frame():
    """The 下一張 preview is the signal that makes deck-cycle tracking exact from play 1.

    It is READ but not yet trusted: on the one saved frame it returns margin 0.065, below the per-slot amb
    threshold (0.12), because the preview card is dimmed like an unaffordable hand card. The test pins that the
    value is exposed and bounded, not that it is correct - claiming accuracy here would repeat the mistake this
    review is about.
    """
    import numpy as np
    from PIL import Image
    from pathlib import Path
    from autoplay.senses import Senses

    frame = Path(__file__).resolve().parents[1] / "docs" / "evidence" / "hand_decoder" / "all_affordable.png"
    st = Senses().read(np.asarray(Image.open(frame).convert("RGB")))
    nc = st.get("next_card")
    assert nc and nc["name"] and 0.0 <= nc["conf"] <= 1.0
