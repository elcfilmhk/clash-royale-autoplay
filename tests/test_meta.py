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


# Real screen 2026-12-15: the options are stacked VERTICALLY (火球 at y~210, 野蠻人小屋 at y~448), both centred on
# x=400. The first version split left/right, saw only one side, and always fell through to skipping.
EVENT_VERTICAL = [
    tok("剩餘時間", 696, 14, 764, 32),
    tok("D:44", 564, 40, 640, 66),
    tok("選擇隨機事件", 308, 86, 496, 120),
    tok("火球", 314, 210, 374, 240),
    tok("停下、掉落、翻滾", 316, 244, 492, 274),
    tok("旋風法術和火球組合", 314, 274, 538, 304),
    tok("野蠻人小屋", 314, 448, 450, 482),
    tok("額外精銳", 316, 484, 406, 512),
    tok("召喚精銳野蠻人", 314, 514, 490, 544),
    tok("跳過選擇", 358, 725, 446, 753),
    tok("下次獲得兩個隨機事件！", 270, 754, 528, 784),
]


def test_picks_the_block_naming_a_deck_card():
    zh = {"Fireball": "火球", "Goblins": "哥布林"}
    kind, x, y = meta.choose_event(EVENT_VERTICAL, ["Goblins", "Fireball"], zh=zh)
    assert kind == "choose"
    assert 200 <= y <= 320, "must tap the 火球 block, not the 野蠻人小屋 block below it"


def test_picks_the_bottom_block_when_that_is_the_match():
    zh = {"Barbarian Hut": "野蠻人小屋", "Goblins": "哥布林"}
    kind, x, y = meta.choose_event(EVENT_VERTICAL, ["Goblins", "Barbarian Hut"], zh=zh)
    assert kind == "choose"
    assert 440 <= y <= 560


def test_skips_when_neither_option_touches_the_deck():
    zh = {"Goblins": "哥布林", "Giant": "巨人"}
    kind, x, y = meta.choose_event(EVENT_VERTICAL, ["Goblins", "Giant"], zh=zh)
    assert kind == "skip"
    assert 330 <= x <= 470 and 720 <= y <= 760


def test_skips_when_both_options_match():
    zh = {"Fireball": "火球", "Barbarian Hut": "野蠻人小屋"}
    kind, _, _ = meta.choose_event(EVENT_VERTICAL, ["Fireball", "Barbarian Hut"], zh=zh)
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


def test_card_choice_screen_is_recognised():
    assert meta.screen_state(["選擇您卡牌", "離對戰開始還有："]) == "card_choice"


def test_card_choice_targets_one_of_the_offered_cards():
    """Real screen 2026-12-15: 選擇您的卡牌 header, two cards side by side, then the countdown."""
    toks = [tok("選擇您卡牌", 280, 330, 520, 370),
            tok("離對戰開始還有：", 310, 700, 490, 730),
            tok("21秒", 360, 740, 440, 790)]
    pt = meta.card_choice_target(toks)
    assert pt is not None
    assert pt is not None and pt[0] < 400, "takes the left option deterministically"


def test_card_choice_ignores_other_screens():
    assert meta.card_choice_target([tok("皇室通行券", 0, 0, 100, 40)]) is None


def test_reward_pick_finds_the_gold_box_on_the_result_screen():
    """Real frame 0119: 獎勵 / 對方已選擇，該你囉！ / 375 / 確定 with a 25 s counter."""
    toks = [tok("獲勝者！", 326, 121, 466, 167),
            tok("獎勵", 378, 862, 424, 888),
            tok("對方已選擇，該你囉！", 396, 992, 602, 1023),
            tok("375", 498, 1062, 552, 1088),
            tok("確定", 372, 1158, 430, 1190),
            tok("25", 568, 1230, 604, 1256)]
    pt = meta.reward_pick_target(toks)
    assert pt is not None and abs(pt[0] - 525) < 5 and abs(pt[1] - 1075) < 5


def test_reward_pick_is_none_on_a_ladder_result():
    toks = [tok("獲勝者！", 300, 120, 500, 170), tok("確定", 372, 1158, 430, 1190), tok("+30", 560, 400, 640, 440)]
    assert meta.reward_pick_target(toks) is None


def test_leave_dialog_answers_stay():
    """Real frame 0120: the forfeit dialog pops over the result screen."""
    toks = [tok("離開這個回合？", 270, 404, 534, 458),
            tok("你還沒有鎖定選擇。如果現在離開將使回合結", 152, 710, 654, 740),
            tok("留下", 206, 862, 284, 906),
            tok("離開", 518, 862, 598, 904)]
    pt = meta.leave_dialog_target(toks)
    assert pt is not None and 200 <= pt[0] <= 290, "must answer 留下, never 離開"


def test_event_expiry_fallback_takes_the_top_option():
    """Real frame runs/miss-123122.jpg: clock at 0 秒, the 跳過選擇 button already gone, options 地獄飛龍 / 治療精靈."""
    toks = [tok("0:44", 562, 40, 640, 66),
            tok("biash promd", 70, 56, 250, 80),
            tok("選擇隨機事件", 308, 206, 496, 240),
            tok("地獄飛龍", 313, 327, 420, 360),
            tok("腐壞龍息", 316, 364, 420, 392),
            tok("射程+100%", 316, 394, 440, 420),
            tok("治療精靈", 314, 570, 420, 600),
            tok("範圍治療還會對敵人造成傷害", 314, 634, 640, 666),
            tok("•O秒", 364, 818, 440, 844)]
    d = meta.choose_event_detail(toks, ["Goblins", "Giant"], zh={"Goblins": "哥布林", "Giant": "巨人"})
    assert d["kind"] == "choose"
    assert d["option"] == "地獄飛龍"
    assert 320 <= d["y"] <= 380
