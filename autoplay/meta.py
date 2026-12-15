"""Mode-agnostic meta layer: recognise what screen the game is on and act, whichever mode is running.

The game is no longer one ladder. Since 2026-12-13 the tablet shows at least two modes behind the same 對戰 tab:

  ladder      「對戰」 - trophies, crowns, 30-match blocks
  campaign    「每日額外獎勵」 -> 「選擇隨機事件」 (timed two-option draft) -> a battle scored on GOLD, paying
              禮物代幣, no trophies

A bot that assumes ladder either stalls on the event screen or plays the wrong objective. This module keeps those
decisions in one tested place: classify the screen, pick a campaign event that buffs a card in the current deck (instead
of always skipping), and never let a claim path reach a purchase button.
"""
import json
import os

# Any of these on screen means a purchase flow is reachable - never tap while one is present.
PURCHASE_TOKENS = ("購買", "特惠", "解鎖", "HK$", "Google Play", "支持內容創作者", "升級！", "立即升級")

REWARD_TOKENS = ("領取", "領取獎勵", "免費", "開啟寶箱", "開啟", "收取")
DISMISS_TOKENS = ("確定", "繼續", "關閉", "再來一場", "取消")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def zh_map():
    """English card name -> Traditional Chinese name, from the collection census."""
    path = os.path.join(ROOT, "data", "collection.json")
    try:
        cards = json.load(open(path)).get("cards", {})
    except Exception:
        return {}
    return {en: v.get("zh") for en, v in cards.items() if isinstance(v, dict) and v.get("zh")}


def screen_state(texts):
    """Classify by vocabulary the game itself prints. Order matters: specific screens first."""
    joined = " ".join(texts)
    if any(t in joined for t in PURCHASE_TOKENS):
        return "purchase"
    if "選擇隨機事件" in joined or "跳過選擇" in joined:
        return "event"
    if any(t in joined for t in ("獲勝者", "對戰結束", "再來一場", "時間到")):
        return "result"
    if any(t in joined for t in ("每日額外獎勵", "皇室通行券")):
        return "lobby"
    if any(t in joined for t in ("剩餘時間", "下一張")):
        return "battle"
    return "unknown"


def _center(tok):
    return int((tok["x0"] + tok["x1"]) / 2), int((tok["y0"] + tok["y1"]) / 2)


def choose_event(toks, deck_en, zh=None):
    """Pick a campaign event option, or skip when nothing buffs the deck.

    The event screen offers two options side by side: a title (card name) and a one-line description each, plus
    「跳過選擇」 at the bottom. We match option text against the Chinese names of the eight deck cards, so an option that
    upgrades a card we actually play wins; two options matching or none matching -> skip (a skip token is cheaper than
    a dead modifier on a card we never draw).

    Returns ("choose", x, y) | ("skip", x, y) | (None, 0, 0) when the screen is not an event screen.
    """
    zh = zh or zh_map()
    texts = [t["text"] for t in toks]
    if not any("選擇隨機事件" in x or "跳過選擇" in x for x in texts):
        return None, 0, 0

    skip_tok = next((t for t in toks if "跳過選擇" in t["text"]), None)
    if skip_tok is None and not any("選擇隨機事件" in x for x in texts):
        return None, 0, 0

    skip_y = skip_tok["y0"] if skip_tok else 10 ** 6
    body = [t for t in toks if t["y0"] < skip_y and "選擇隨機事件" not in t["text"]
            and "跳過選擇" not in t["text"] and "下次獲得" not in t["text"]]
    left = [t for t in body if (t["x0"] + t["x1"]) / 2 < 400]
    right = [t for t in body if (t["x0"] + t["x1"]) / 2 >= 400]

    deck_zh = [zh.get(c, "").strip() for c in deck_en if zh.get(c)]
    deck_zh = [z for z in deck_zh if z and not z.startswith("出戰")]

    def hits(side):
        blob = " ".join(t["text"] for t in side)
        return sum(1 for z in deck_zh if z and z in blob)

    hl, hr = hits(left), hits(right)
    pick = None
    if hl > hr:
        pick = left
    elif hr > hl:
        pick = right
    if pick:
        # tap the largest text block on that side: that is the option's title, the card it buffs
        title = max(pick, key=lambda t: (t["y1"] - t["y0"], t["x1"] - t["x0"]))
        return "choose", *_center(title)
    if skip_tok is not None:
        return "skip", *_center(skip_tok)
    return None, 0, 0


def safe_claim_target(toks):
    """Return the centre of a claim or dismiss button, never anything inside a purchase screen."""
    texts = [t["text"] for t in toks]
    if any(t in " ".join(texts) for t in PURCHASE_TOKENS):
        return None
    for t in toks:
        if t["text"] in DISMISS_TOKENS or t["text"] in REWARD_TOKENS:
            return _center(t)
    return None
