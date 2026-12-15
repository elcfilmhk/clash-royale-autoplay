"""Campaign (混沌試煉 / 每日額外獎勵) mode: gold objective, fast draft, stage loop, per-match logging.

Offline only: synthetic OCR token lists (including the real vertical draft layout from test_meta) and synthetic
engine states. No device calls.
"""
import json
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

import autoplay.engine as engine  # noqa: E402
from autoplay import meta, runner, strategy  # noqa: E402
from autoplay.engine import decide  # noqa: E402
from test_meta import EVENT_VERTICAL, tok  # noqa: E402


def _reset_engine():
    engine._RECENT.clear()
    engine._MEMT["last"] = -1e9
    engine._LASTDEPLOY["name"], engine._LASTDEPLOY["t"] = None, -1e9
    engine._RATE["log"].clear()
    engine._HOLD["start"], engine._HOLD["last"] = None, 0.0
    engine._LANE["flip"] = 0
    engine._LAST["name"], engine._LAST["t"] = None, -1e9
    engine._SPAWN["t"] = -1e9
    engine._LOWCONF["slot"], engine._LOWCONF["t"] = None, -1e9


@pytest.fixture(autouse=True)
def _clean():
    _reset_engine()
    yield


# --- meta: campaign lobby / stage header / tokens ------------------------------------------------

def test_campaign_lobby_entry_and_target():
    lobby = [tok("每日額外獎勵", 300, 500, 500, 560), tok("對戰", 100, 900, 200, 940)]
    assert meta.is_campaign_lobby([t["text"] for t in lobby])
    assert meta.campaign_entry_target(lobby) == (400, 530)
    chaos = [tok("混沌試煉", 320, 620, 480, 680)]
    assert meta.is_campaign_lobby([t["text"] for t in chaos])
    assert meta.campaign_entry_target(chaos) == (400, 650)
    assert not meta.is_campaign_lobby(["對戰", "皇室通行券"])
    # 2026-12-15 late: a bare 對戰 lobby now yields the measured mode-icon centre (600, 1000) instead of None, because
    # the timer label OCRs at 0.3 on some frames and the None path made the caller tap the ladder 對戰 button.
    assert meta.campaign_entry_target([tok("對戰", 100, 900, 200, 940)]) == (600, 1000)


def test_campaign_stage_header_variants():
    assert meta.campaign_stage(["混沌試煉", "第 3 關", "剩餘時間", "D:44"]) == 3
    assert meta.campaign_stage(["關卡12", "倒數"]) == 12
    assert meta.campaign_stage(["STAGE 7", "混沌試煉"]) == 7
    assert meta.campaign_stage(["皇室通行券", "對戰"]) is None
    assert meta.is_countdown(["D:44"])
    assert meta.is_countdown(["0:03"])
    assert meta.is_countdown(["3"])
    assert meta.is_countdown(["倒數"])
    assert not meta.is_countdown(["獲勝者！", "確定"])


def test_tokens_from_result():
    assert meta.tokens_from_result(["時間到，沒有禮物代幣"]) == 0
    assert meta.tokens_from_result(["獲勝者！", "禮物代幣 x3"]) == 3
    assert meta.tokens_from_result(["禮物代幣+2"]) == 2
    assert meta.tokens_from_result(["獲勝者！", "確定"]) is None


# --- meta: fast draft detail + OCR cache ---------------------------------------------------------

def test_draft_detail_names_the_option_taken():
    zh = {"Fireball": "火球", "Goblins": "哥布林"}
    d = meta.choose_event_detail(EVENT_VERTICAL, ["Goblins", "Fireball"], zh=zh)
    assert d["kind"] == "choose"
    assert d["option"] == "火球"
    assert 200 <= d["y"] <= 320


def test_draft_detail_names_skip():
    zh = {"Goblins": "哥布林", "Giant": "巨人"}
    d = meta.choose_event_detail(EVENT_VERTICAL, ["Goblins", "Giant"], zh=zh)
    assert d["kind"] == "skip"
    assert d["option"] == "skip"
    assert 330 <= d["x"] <= 470 and 720 <= d["y"] <= 760


def test_ocr_cache_reuses_tokens_on_an_unchanged_screen():
    calls = {"n": 0}

    def ocr_fn():
        calls["n"] += 1
        return EVENT_VERTICAL

    cache = meta.TokenCache()
    frame = np.zeros((720, 1280, 3), dtype=np.uint8)
    toks1 = cache.tokens(frame, ocr_fn)
    toks2 = cache.tokens(frame.copy(), ocr_fn)        # same picture -> no second OCR
    assert calls["n"] == 1
    assert cache.ocr_calls == 1 and cache.hits == 1
    assert toks2 is toks1

    frame[200:400, 300:500] = 255                    # screen changed -> OCR once more
    cache.tokens(frame, ocr_fn)
    assert calls["n"] == 2 and cache.ocr_calls == 2

    cache.invalidate()
    cache.tokens(frame, ocr_fn)
    assert calls["n"] == 3


def test_fast_pick_on_cached_tokens_uses_precomputed_choice():
    """The second poll of the same draft screen reuses tokens; choose_event is pure Python microseconds."""
    zh = {"Fireball": "火球", "Goblins": "哥布林"}
    cache = meta.TokenCache()
    frame = np.full((720, 1280, 3), 40, dtype=np.uint8)
    calls = {"n": 0}

    def ocr_fn():
        calls["n"] += 1
        return EVENT_VERTICAL

    toks = cache.tokens(frame, ocr_fn)
    d1 = meta.choose_event_detail(toks, ["Goblins", "Fireball"], zh=zh)
    toks2 = cache.tokens(frame.copy(), ocr_fn)
    d2 = meta.choose_event_detail(toks2, ["Goblins", "Fireball"], zh=zh)
    assert calls["n"] == 1
    assert d1 == d2 and d2["kind"] == "choose" and d2["option"] == "火球"


# --- strategy profile ---------------------------------------------------------------------------

def test_campaign_profile_is_a_gold_cycle_profile():
    lad = strategy.get("9.12")
    camp = strategy.for_mode("9.12", "campaign")
    assert camp.version == lad.version + "-campaign"
    assert camp.name.startswith("campaign-")
    # gold objective: cheap cycle, no ladder win-condition push, defend only near a tower
    assert camp.win_condition == "cycle"
    assert camp.hold_for_wincon is False
    assert camp.push_enabled is False
    assert camp.cycle_at == 9.0      # raised from 4.0 (2026-12-15): the gold premise was retracted, 4.0 dumped a card at the bridge every 5 s
    assert camp.cycle_max_y == 600
    assert camp.defend_only_when_tower_threatened is True
    assert camp.defend_threat_y == 640      # lowered from 760 on 2026-12-15: wins defended 13x vs 6x, losses ended 35 s sooner
    assert camp.attack_floor_enabled is False
    assert camp.spawner_card == ""


def test_ladder_profile_is_untouched():
    lad = strategy.get("9.12")
    assert strategy.for_mode("9.12", "ladder") is lad
    assert lad.push_enabled is True
    assert lad.defend_only_when_tower_threatened is False
    # building a campaign profile must never mutate the ladder registry instance
    before = {k: v for k, v in vars(lad).items() if not k.startswith("_")}
    strategy.for_mode("9.12", "campaign")
    after = {k: v for k, v in vars(lad).items() if not k.startswith("_")}
    assert before == after
    assert "campaign" not in lad.version


# --- engine behaviour ---------------------------------------------------------------------------

def _state(elixir=5.0, threats=(), hand=None, elapsed=60.0):
    hand = hand or [
        {"name": "Spear Goblins", "cost": 2, "slot": 0, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Knight", "cost": 3, "slot": 1, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Archers", "cost": 3, "slot": 2, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Fireball", "cost": 4, "slot": 3, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
    ]
    return {"elixir": elixir, "hand": hand, "threats": list(threats), "all_units": [], "elixir_mult": 1.0,
            "elapsed": elapsed, "towers": [], "enemy_towers": [{"x": 200, "w": 83}, {"x": 600, "w": 83}],
            "our_towers": [{"x": 200, "w": 83}, {"x": 600, "w": 83}],
            "enemy_units": list(threats), "new_enemy": None}


def test_campaign_cycles_instead_of_defending_a_distant_threat():
    far = [{"side": "enemy", "x": 300, "y": 520, "w": 30, "h": 8}]
    camp = strategy.for_mode("9.12", "campaign")
    # cycle_at is 9.0 now (was 4.0): at 5 elixir the campaign profile holds instead of cycling, so this test asks
    # at a bar where a cycle is the intended action.
    d = decide(_state(elixir=10.0, threats=far), camp)
    assert d is not None and "CYCLE" in d["reason"], d


def test_ladder_still_defends_the_same_distant_threat():
    far = [{"side": "enemy", "x": 300, "y": 520, "w": 30, "h": 8}]
    d = decide(_state(elixir=5.0, threats=far), strategy.get("9.12"))
    assert d is not None and d["reason"].startswith("DEFEND"), d


def test_campaign_defends_a_threat_near_a_tower():
    near = [{"side": "enemy", "x": 300, "y": 800, "w": 30, "h": 8}]
    camp = strategy.for_mode("9.12", "campaign")
    d = decide(_state(elixir=5.0, threats=near), camp)
    assert d is not None and d["reason"].startswith("DEFEND"), d


def test_campaign_profile_never_runs_the_ladder_win_condition_push():
    hand = [
        {"name": "Giant", "cost": 5, "slot": 0, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Knight", "cost": 3, "slot": 1, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Archers", "cost": 3, "slot": 2, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Fireball", "cost": 4, "slot": 3, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
    ]
    _reset_engine()
    ladder_d = decide(_state(elixir=9.8, hand=hand), strategy.get("9.12"))
    assert ladder_d is not None and ladder_d["card"]["name"] == "Giant", ladder_d
    assert ladder_d["reason"].startswith(("PUSH", "ATTACK-FLOOR")), ladder_d
    _reset_engine()
    camp_d = decide(_state(elixir=10.0, hand=hand), strategy.for_mode("9.12", "campaign"))
    assert camp_d is not None and "CYCLE" in camp_d["reason"], camp_d
    assert camp_d["card"]["name"] != "Giant"


# --- per-match campaign logging -----------------------------------------------------------------

def test_campaign_row_has_mode_stage_gold_tokens_and_event_choice():
    res = {"verdict": "win", "basis": "banner_y=144", "gold_top": 14711, "gold_bottom": 4639,
           "tokens": ["獲勝者！", "禮物代幣 x3", "確定"], "deploys": 31, "defends": 9,
           "duration_s": 180.2, "strategy": "9.12.0-campaign"}
    row = runner.build_campaign_row(res, 4, "火球", build="abc123", ts="2026-12-15T10:00:00")
    assert row["mode"] == "campaign"
    assert row["stage"] == 4
    assert row["gold_ours"] == 4639 and row["gold_theirs"] == 14711
    assert row["tokens"] == 3
    assert row["event_choice"] == "火球"
    assert row["verdict"] == "win"
    assert row["build"] == "abc123" and row["ts"] == "2026-12-15T10:00:00"


def test_campaign_row_records_zero_tokens_and_skip():
    res = {"verdict": "loss", "basis": "gold-fallback", "gold_top": 14658, "gold_bottom": 0,
           "tokens": ["時間到，沒有禮物代幣", "確定"], "deploys": 16, "defends": 2}
    row = runner.build_campaign_row(res, 2, "skip", build="abc", ts="t")
    assert row["tokens"] == 0
    assert row["event_choice"] == "skip"
    assert row["stage"] == 2


def test_campaign_log_line_is_parseable():
    row = {"stage": 4, "gold_ours": 4639, "gold_theirs": 14711, "tokens": 3,
           "event_choice": "火球", "verdict": "win"}
    line = runner.campaign_log_line(row)
    assert line.strip().startswith("CAMPAIGN:")
    assert "stage=4" in line
    assert "gold ours=4639" in line and "theirs=14711" in line
    assert "tokens=3" in line
    assert "event=火球" in line


def test_campaign_row_lands_in_the_day_log_jsonl(tmp_path):
    p = tmp_path / "results.jsonl"
    row = runner.build_campaign_row(
        {"verdict": "win", "basis": "banner_y=144", "gold_top": 100, "gold_bottom": 200,
         "tokens": ["禮物代幣 x1"], "deploys": 20, "defends": 5},
        3, "野蠻人小屋", build="abc", ts="2026-12-15T10:00:00")
    runner._append_jsonl(str(p), row)
    got = json.loads(p.read_text().strip().splitlines()[-1])
    assert got["mode"] == "campaign"
    assert got["stage"] == 3
    assert got["gold_ours"] == 200 and got["gold_theirs"] == 100
    assert got["tokens"] == 1
    assert got["event_choice"] == "野蠻人小屋"


def test_runner_has_re_imported():
    """The reward-card branch uses re.search; `assert 'import re' in s` matched 'import requests' and let a NameError
    through - the suite passed while the run crashed on its first screen. Check the name, not the text."""
    import autoplay.runner as _r
    assert _r.re.search(r"[Xx×]\s?\d", "X500")


def test_round1_event_draft_is_never_skipped():
    """The round-1 pick becomes the legendary event at round 4, so force_choose takes an option instead of the skip token."""
    zh = {"Goblins": "哥布林", "Giant": "巨人"}
    d = meta.choose_event_detail(EVENT_VERTICAL, ["Goblins", "Giant"], zh=zh, force_choose=True)
    assert d["kind"] == "choose", d
    assert d["option"] and d["option"] != "skip"
    assert 200 <= d["y"] <= 400


def _tok(text, x0=500, y0=1000, x1=560, y1=1030):
    return {"text": text, "x0": x0, "y0": y0, "x1": x1, "y1": y1, "conf": 0.9}


def test_reward_pick_falls_back_to_the_measured_gold_box():
    """OCR reads the 375 amount in only 1 of 7 pick screens (docs/CAMPAIGN-REWARD.md); geometry must carry the rest."""
    toks = [_tok("獲勝者！", 300, 140, 500, 180), _tok("對方已選擇，該你囉！", 300, 940, 700, 980)]
    assert meta.reward_pick_target(toks) == meta.REWARD_GOLD_BOX


def test_reward_pick_is_none_after_expiry():
    toks = [_tok("獲勝者！", 300, 140, 500, 180), _tok("時間到，沒有禮物代幣", 300, 1000, 700, 1040)]
    assert meta.reward_pick_target(toks) is None


def test_reward_pick_prefers_the_read_amount_over_geometry():
    toks = [_tok("獎勵", 300, 900, 400, 940), _tok("375", 520, 1070, 560, 1100)]
    assert meta.reward_pick_target(toks) == (540, 1085)


def test_campaign_defence_uses_a_dealt_troop_not_a_spell():
    """Random decks contain none of the ladder candidate names; before this it defended with Rage and Miner."""
    hand = [
        {"name": "Rage", "cost": 2, "slot": 0, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Miner", "cost": 3, "slot": 1, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Bowler", "cost": 5, "slot": 2, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Princess", "cost": 3, "slot": 3, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
    ]
    near = [{"side": "enemy", "x": 300, "y": 820, "w": 30, "h": 8}]
    camp = strategy.for_mode("9.12", "campaign")
    d = decide(_state(elixir=5.0, threats=near, hand=hand), camp)
    assert d is not None and d["reason"].startswith("DEFEND"), d
    assert d["card"]["name"] != "Rage", d


def test_campaign_profile_lowers_the_ambiguity_bar_to_the_measured_margin():
    """docs/CAMPAIGN-READER.md: margin >=0.05 is 1.00 precise, so the ladder bar (0.12) just forced LOW-CONF."""
    camp = strategy.for_mode("9.12", "campaign")
    assert camp.amb_margin == 0.05
    assert camp.hand_gap_floor == 0.05


def test_reward_pick_ignores_circled_digit_tokens():
    """str.isdigit() accepts '①1' and int() then raises ValueError - run 38 crashed on exactly that token."""
    toks = [{"text": "獎勵", "x0": 300, "y0": 900, "x1": 400, "y1": 940, "conf": 0.9},
            {"text": "①1", "x0": 500, "y0": 1000, "x1": 540, "y1": 1030, "conf": 0.4}]
    assert meta.reward_pick_target(toks) == meta.REWARD_GOLD_BOX
