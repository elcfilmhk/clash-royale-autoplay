"""The meta layer: classify the screen, pick a campaign event, never tap into a purchase."""
from autoplay import meta


def tok(text, x0, y0, x1, y1):
    return {"text": text, "x0": x0, "y0": y0, "x1": x1, "y1": y1}


def test_screen_states():
    assert meta.screen_state(["選擇隨機事件", "跳過選擇"]) == "event"
    assert meta.screen_state(["獲勝者！", "確定"]) == "result"
    assert meta.screen_state(["皇室通行券", "對戰"]) == "lobby"
    assert meta.screen_state(["剩餘時間", "下一張"]) == "battle"
    assert meta.screen_state(["特惠", "解鎖野蠻人之王！"]) == "purchase"
    # purchase wins over anything else on the same screen
    assert meta.screen_state(["獲勝者", "購買", "確定"]) == "purchase"


EVENT = [
    tok("選擇隨機事件", 300, 300, 520, 340),
    tok("加農炮戰車", 60, 520, 220, 560),
    tok("登場時自帶護盾", 60, 580, 240, 610),
    tok("萬箭齊發", 520, 520, 680, 560),
    tok("雙重箭雨", 520, 580, 660, 610),
    tok("跳過選擇", 330, 740, 470, 780),
]


def test_event_picks_the_option_that_buffs_a_deck_card(monkeypatch):
    zh = {"Arrows": "萬箭齊發", "Goblins": "哥布林"}
    kind, x, y = meta.choose_event(EVENT, ["Goblins", "Arrows"], zh=zh)
    assert kind == "choose"
    assert x > 400, "the right-hand option buffs 萬箭齊發 (Arrows) which is in the deck"


def test_event_skips_when_neither_option_touches_the_deck(monkeypatch):
    zh = {"Goblins": "哥布林", "Giant": "巨人"}
    kind, x, y = meta.choose_event(EVENT, ["Goblins", "Giant"], zh=zh)
    assert kind == "skip"
    assert 330 <= x <= 470 and 740 <= y <= 780


def test_event_skips_when_both_options_match(monkeypatch):
    zh = {"Cannon Cart": "加農炮戰車", "Arrows": "萬箭齊發"}
    kind, _, _ = meta.choose_event(EVENT, ["Cannon Cart", "Arrows"], zh=zh)
    assert kind == "skip"


def test_not_an_event_screen_returns_none():
    kind, _, _ = meta.choose_event([tok("皇室通行券", 0, 0, 100, 40)], ["Goblins"], zh={})
    assert kind is None


def test_safe_claim_refuses_a_purchase_screen():
    assert meta.safe_claim_target([tok("購買", 100, 100, 200, 140), tok("確定", 300, 300, 400, 340)]) is None


def test_safe_claim_takes_a_dismiss_button():
    x, y = meta.safe_claim_target([tok("獲勝者！", 100, 100, 300, 140), tok("確定", 360, 1150, 440, 1190)])
    assert (x, y) == (400, 1170)


def test_zh_map_covers_the_deck():
    zh = meta.zh_map()
    for c in ("Goblins", "Archers", "Giant", "Fireball"):
        assert c in zh, f"{c} has no Chinese name in the collection census"
