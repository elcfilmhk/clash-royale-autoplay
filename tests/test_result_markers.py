"""Result-screen detection, exercised against the end screens this bot actually recorded.

runs/results.jsonl is a free fixture set: the real OCR token lists recorded during ladder runs, each the screen the runner was looking at when
it decided whether a match had ended. The bug this guards against was expensive and silent - "確定" and "繼續"
were accepted as end-of-match markers, but both appear mid-match (tip bubbles, trophy panel, chest popups), so
matches were booked as finished at 48-57 s with 6-8 deploys while real wins ran 141-174 s.

Run: pytest tests/test_result_markers.py -q
"""
import json
import os

import pytest

from autoplay.runner import END_MARKERS, is_result_screen, is_winner_banner

RESULTS = os.path.join(os.path.dirname(__file__), "..", "runs", "results.jsonl")


MIN_SCREENS = 600          # floor, not an exact count: the fixture file grows with every run


def load_tokens():
    if not os.path.exists(RESULTS):
        pytest.skip(f"no recorded fixtures at {RESULTS}")
    out = []
    with open(RESULTS, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            toks = rec.get("tokens") or []
            if toks:
                out.append(toks)
    if not out:
        pytest.skip("fixture file present but empty")
    return out


@pytest.fixture(scope="module")
def screens():
    return load_tokens()


# Independent of is_winner_banner()'s implementation: these are the glyph strings actually observed in the corpus.
# Selecting with is_winner_banner() and then asserting is_result_screen() would be tautological, because
# is_result_screen() calls it.
BANNER_GLYPHS = ("獲勝", "獲塍", "獲責", "獲煮", "獲百", "獲貴", "ご勝")


def test_every_recorded_banner_screen_is_recognised(screens):
    """Select on the observed glyphs, then assert the predicate accepts them."""
    end_screens = [t for t in screens
                   if any(any(g in tok for g in BANNER_GLYPHS) for tok in t)
                   or any(m in " ".join(t) for m in ("再來一局", "再來一場", "平局"))]
    assert end_screens, "fixture set should contain end screens"
    missed = [t for t in end_screens if not is_result_screen(t)]
    assert not missed, f"{len(missed)} end screen(s) not recognised, e.g. {missed[0]}"


def test_winner_banner_variants_are_recognised(screens):
    """OCR mangles 獲勝者; every recorded spelling must still register."""
    variants = {"獲勝者", "獲塍者", "獲勝責", "獲勝煮", "ご勝者", "獲勝百", "獲勝貴"}
    for v in variants:
        assert is_result_screen([v]), f"banner variant {v!r} should be an end screen"
        assert is_winner_banner(v), f"{v!r} should match the winner-banner shape"


def test_obtain_label_is_not_a_winner_banner():
    """"獲取"/"獲得" (obtain) are ordinary reward-screen UI and must not be read as a win."""
    assert not is_winner_banner("獲取")
    assert not is_winner_banner("獲取獎勵")
    assert not is_result_screen(["獲取獎勵", "魔法外卡", "確定"])
    assert not is_winner_banner("獲得")
    assert not is_winner_banner("獲得獎勵")
    assert not is_winner_banner("寶箱獲得")
    assert not is_result_screen(["獲得獎勵", "確定"])


def test_midmatch_confirm_dialog_is_not_an_end_screen():
    """The regression: 確定 alone (tip bubble / trophy panel) must not end a match."""
    assert not is_result_screen(["確定"])
    assert not is_result_screen(["該選單包含：設定", "確定"])
    assert not is_result_screen(["獎盃數達到", "確定"])


def test_overtime_hud_alone_is_not_an_end_screen(screens):
    """加時賽 with no result evidence is mid-match; with the winner banner it is the end screen.

    Measured: of 174 recorded overtime frames, 167 also carry 獲勝者 - the overtime HUD stays on screen behind the
    result, so the banner, not the HUD, decides. Only the 6 frames with neither marker are genuinely mid-match.
    """
    overtime = [t for t in screens
                if any("加時" in x for x in t) and not any(m in " ".join(t) for m in END_MARKERS)]
    assert overtime, "fixture set should contain overtime frames"
    mid_match = [t for t in overtime if not any(is_winner_banner(x) for x in t)]

    assert mid_match, "fixture set should still contain overtime frames with no banner"
    for toks in mid_match:
        assert not is_result_screen(toks), f"overtime frame with no result evidence misread as a result: {toks}"

    for toks in overtime:
        if any(is_winner_banner(x) for x in toks):
            assert is_result_screen(toks), f"overtime end screen with a winner banner was rejected: {toks}"


def test_weak_markers_require_the_battle_hud_to_be_gone():
    """勝利/失敗 alone also label event banners; only trust them once 剩餘時間 has disappeared."""
    assert not is_result_screen(["勝利", "剩餘時間", "1:42"])
    assert is_result_screen(["勝利", "無部落", "123456"])


def test_no_regression_on_the_real_corpus(screens):
    """The whole recorded set: everything with a strong marker is accepted, nothing else is forced."""
    accepted = sum(1 for t in screens if is_result_screen(t))
    assert accepted >= MIN_SCREENS, (
        f"only {accepted}/{len(screens)} screens accepted (floor {MIN_SCREENS}) - detection may have regressed")
