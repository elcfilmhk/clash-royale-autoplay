"""A reward reveal is a grant even when it never prints 已領取.

Measured 2026-12-09: claiming a collection-level milestone showed only `寶石 X30` plus a 確定 button. The old
standard demanded a completed-state string, so the script booked nothing while gems went 380 -> 410 - it claimed
the reward and then reported "nothing new" for the same run.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from tools.claim_rewards import granted_evidence  # noqa: E402


def test_reveal_panel_counts_as_a_grant():
    assert granted_evidence("寶石 X30 確定") is True
    assert granted_evidence("金幣 X500 確定") is True


def test_completed_state_still_counts():
    assert granted_evidence("已領取") is True
    assert granted_evidence("已解鎖！ 確定") is True


def test_informational_panel_is_not_a_grant():
    """The trophy preview says 升級後還可獲得 10 - that is a promise, not a claim."""
    assert granted_evidence("升級後還可獲得 10 確定") is False


def test_a_bare_confirm_is_not_a_grant():
    assert granted_evidence("確定") is False
    assert granted_evidence("") is False
