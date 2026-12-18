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
import re

# Any of these on screen means a purchase flow is reachable - never tap while one is present.
PURCHASE_TOKENS = ("購買", "特惠", "解鎖", "HK$", "Google Play", "支持內容創作者", "升級！", "立即升級")

# The lobby entry points into campaign (Chaos Trials / daily bonus).
# 每日額外獎勵 was the old lobby label; since 2026-12-15 the lobby only shows a mode icon with a timer, and the
# campaign is reached through 遊戲模式 -> 選卡混沌試煉 (measured: mode list at 榮耀之路 / 合成奇兵 / 選卡混沌試煉 /
# 競技模式, the campaign entry at (183,985)). Both routes are accepted.
CAMPAIGN_LOBBY_TOKENS = ("每日額外獎勵", "混沌試煉", "選卡混沌試煉", "遊戲模式")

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
    if "選擇您卡牌" in joined or "請先選擇卡牌" in joined:
        return "card_choice"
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


def _blocks(tokens, gap=60):
    """Group tokens into vertical blocks - the campaign stacks its options top-to-bottom, not left-to-right.

    Measured on a real screen (2026-12-15): 火球 at y=210 and 野蠻人小屋 at y=448, both centred on x=400. A left/right
    split therefore saw ONE side and always fell through to skipping, which is what the logs showed.
    """
    out, cur, last = [], [], None
    for t in sorted(tokens, key=lambda t: t["y0"]):
        if last is not None and t["y0"] - last > gap:
            out.append(cur)
            cur = []
        cur.append(t)
        last = t["y1"]
    if cur:
        out.append(cur)
    return out


def choose_event_detail(toks, deck_en, zh=None, force_choose=False):
    """Like choose_event, but also names the option taken so a match row can log it.

    Returns {"kind": "choose"|"skip"|None, "x": int, "y": int, "option": <title text>|"skip"|None}.
    """
    zh = zh or zh_map()
    texts = [t["text"] for t in toks]
    none = {"kind": None, "x": 0, "y": 0, "option": None}
    if not any("選擇隨機事件" in x or "跳過選擇" in x for x in texts):
        return none

    skip_tok = next((t for t in toks if "跳過選擇" in t["text"]), None)
    skip_y = skip_tok["y0"] if skip_tok else 10 ** 6

    def _is_timer(txt):
        tt = txt.strip()
        return bool(re.match(r"^\d{1,2}:\d{2}$", tt)) or "秒" in tt or "剩餘" in tt

    head = next((t for t in toks if "選擇隨機事件" in t["text"]), None)
    head_y = head["y1"] if head else 0          # nothing above the title is an option (player names live there)

    body = [t for t in toks if head_y < t["y0"] < skip_y
            and "選擇隨機事件" not in t["text"] and "跳過選擇" not in t["text"]
            and "下次獲得" not in t["text"] and "最多可跳過" not in t["text"]
            and "剩餘時間" not in t["text"] and "下一張" not in t["text"]
            and not _is_timer(t["text"])
            # run 21: the round-1 force-choose took "32 6" (a split timer, two digit tokens) as an option title
            and not re.fullmatch(r"[\d\s:.]+", t["text"] or "")]
    deck_zh = [zh.get(c, "") for c in deck_en]
    deck_zh = [z for z in deck_zh if z and not z.startswith("出戰")]

    scored = []
    for blk in _blocks(body):
        blob = " ".join(t["text"] for t in blk)
        hits = sum(1 for z in deck_zh if z and z in blob)
        if hits:
            scored.append((hits, blk))
    # Exactly one block must mention a deck card. Two matching blocks are ambiguous (and the deck can hold two of
    # them), so skipping is the honest answer rather than picking the first.
    winners = [blk for hits, blk in scored if hits == max(h for h, _ in scored)] if scored else []
    best, best_hits = (winners[0], 1) if len(winners) == 1 else (None, 0)
    if best is not None and best_hits == 1:
        title = max(best, key=lambda t: (t["y1"] - t["y0"], t["x1"] - t["x0"]))
        label = min(best, key=lambda t: t["y0"])["text"]
        x, y = _center(title)
        return {"kind": "choose", "x": x, "y": y, "option": label}
    if skip_tok is not None and not force_choose:
        x, y = _center(skip_tok)
        return {"kind": "skip", "x": x, "y": y, "option": "skip"}
    if skip_tok is not None and force_choose:
        # Round-1 rule (official season post): the round-1 pick is UPGRADED into the legendary event at round 4, so
        # spending the skip token there forfeits the upgrade. Take the top option instead of skipping.
        blocks = _blocks(body)
        if blocks:
            blk = blocks[0]
            title = max(blk, key=lambda t: (t["y1"] - t["y0"], t["x1"] - t["x0"]))
            label = min(blk, key=lambda t: t["y0"])["text"]
            x, y = _center(title)
            return {"kind": "choose", "x": x, "y": y, "option": label}
    # No skip button and nothing matches the deck: the clock is at 0 秒 and the draft is about to expire with
    # nothing taken (measured: 地獄飛龍 / 治療精靈 at •O秒). Any modifier beats a wasted draft, so take the top block.
    blocks = _blocks(body)
    if blocks:
        blk = blocks[0]
        title = max(blk, key=lambda t: (t["y1"] - t["y0"], t["x1"] - t["x0"]))
        label = min(blk, key=lambda t: t["y0"])["text"]
        x, y = _center(title)
        return {"kind": "choose", "x": x, "y": y, "option": label}
    return none


def choose_event(toks, deck_en, zh=None):
    """Pick a campaign event option, or skip when nothing buffs the deck.

    Options are vertical blocks (title + two description lines each); 跳過選擇 is the bottom block. An option whose
    text mentions one of the deck's Chinese card names wins; two or none matching -> skip, because a skip token is
    cheaper than a modifier on a card we never draw.
    """
    d = choose_event_detail(toks, deck_en, zh=zh)
    return d["kind"], d["x"], d["y"]


# --- campaign screen helpers -------------------------------------------------------------------

_STAGE_RES = (
    re.compile(r"第\s*(\d+)\s*關"),
    re.compile(r"關卡\s*(\d+)"),
    re.compile(r"STAGE\s*(\d+)", re.I),
    re.compile(r"第\s*(\d+)\s*階段"),
)


def is_campaign_lobby(texts):
    """The lobby advertises campaign as 每日額外獎勵 / 混沌試煉."""
    joined = " ".join(texts)
    return any(t in joined for t in CAMPAIGN_LOBBY_TOKENS)


def campaign_entry_target(toks):
    """Centre of the campaign entry: the lobby banner, or 選卡混沌試煉 inside the 遊戲模式 list."""
    for t in toks:
        if "選卡混沌試煉" in t["text"] or "混沌試煉" in t["text"]:
            return _center(t)
    for t in toks:
        if any(w in t["text"] for w in CAMPAIGN_LOBBY_TOKENS):
            return _center(t)
    # lobby shows only a mode icon whose timer sits beside it; the "new mode" button is right of 對戰 at ~ (600,1000)
    if "遊戲模式" not in " ".join(x["text"] for x in toks):
        for t in toks:
            if "天" in t["text"] and "小時" in t["text"] and t["x0"] > 450:
                # The timer label sits at the right edge of the mode icon; the tap must land on the icon (measured:
                # (600,1000) opens 遊戲模式, (694,1020) is empty space and does nothing).
                return (int(t["x0"] + 12), int(t["y1"] + 40))
    # Fallback for the lobby: the timer label OCRs at confidence 0.3 on some frames (run 35) and is then dropped,
    # campaign_entry_target returns None and the caller blindly taps 對戰 - which is the ladder button. The mode icon
    # centre was measured at (600, 1000); use it whenever 對戰 is on screen.
    if "對戰" in " ".join(x["text"] for x in toks):
        return (600, 1000)
    return None


def campaign_stage(texts):
    """Stage number from the campaign stage header (`第 3 關`, `關卡 3`, `STAGE 3`), or None."""
    joined = " ".join(texts)
    for pat in _STAGE_RES:
        m = pat.search(joined)
        if m:
            return int(m.group(1))
    return None


def is_countdown(texts):
    """True when the screen shows a countdown / timer (e.g. `D:44`, `0:03`, `3`, `倒數`)."""
    for t in texts:
        s = (t or "").strip()
        if "倒數" in s:
            return True
        if re.search(r"^(?:D:)?\d{1,2}:\d{2}$", s) or re.search(r"^D:\d{1,2}$", s):
            return True
        if re.search(r"^\d{1,2}$", s):
            return True
    return False


_TOKEN_RES = (
    re.compile(r"禮物代幣\D{0,6}(\d+)"),
    re.compile(r"(\d+)\s*(?:個|枚)?\s*禮物代幣"),
    re.compile(r"額外獎勵\D{0,4}(\d+)\s*(?:個|枚)?代幣"),
    re.compile(r"(?:禮物)?代幣\s*[xX×]\s*(\d+)"),
)


def tokens_from_result(texts):
    """Gift tokens paid by a campaign result screen: int (0 when the screen says none), or None if unstated."""
    joined = " ".join(texts)
    if "沒有禮物代幣" in joined or "沒有代幣" in joined:
        return 0
    for t in texts:
        if "禮物代幣" in t:
            m = re.search(r"(\d+)", t)
            if m:
                return int(m.group(1))
    for pat in _TOKEN_RES:
        m = pat.search(joined)
        if m:
            return int(m.group(1))
    return None


# --- fast OCR cache ----------------------------------------------------------------------------
# The draft pick timer is ~2 s, and a full OCR pass costs ~600-900 ms on the tablet. The screen does not change
# between two frames of the same draft, so a cheap downscaled signature lets the picker reuse the previous OCR
# tokens and tap immediately instead of paying OCR on every poll.

def frame_signature(frame, gw=24, gh=12):
    """Small quantized luminance signature of a frame (numpy array), cheap enough per poll."""
    try:
        import numpy as np
        a = np.asarray(frame)
        if a.ndim == 3:
            a = a[:, :, :3].astype(np.uint32)
            lum = (a[:, :, 0] * 299 + a[:, :, 1] * 587 + a[:, :, 2] * 114) // 1000
        else:
            lum = a.astype(np.uint32)
        h, w = lum.shape[:2]
        ys = np.linspace(0, h - 1, gh).astype(int)
        xs = np.linspace(0, w - 1, gw).astype(int)
        return (lum[np.ix_(ys, xs)] >> 3).astype(np.uint8).tobytes()
    except Exception:
        return repr(frame).encode()[:2048]


class TokenCache:
    """OCR only when the frame signature changes; reuse the tokens on an unchanged screen."""

    def __init__(self):
        self.sig = None
        self.last = None
        self.ocr_calls = 0
        self.hits = 0

    def tokens(self, frame, ocr_fn):
        sig = frame_signature(frame)
        if self.sig == sig and self.last is not None:
            self.hits += 1
            return self.last
        self.last = ocr_fn()
        self.sig = sig
        self.ocr_calls += 1
        return self.last

    def invalidate(self):
        self.sig = None
        self.last = None


def safe_claim_target(toks):
    """Return the centre of a claim or dismiss button, never anything inside a purchase screen."""
    texts = [t["text"] for t in toks]
    if any(t in " ".join(texts) for t in PURCHASE_TOKENS):
        return None
    for t in toks:
        if t["text"] in DISMISS_TOKENS or t["text"] in REWARD_TOKENS:
            return _center(t)
    return None


def card_choice_target(toks):
    """Pre-battle draft: 「選擇您的卡牌」 offers two cards and a ~21 s clock; nothing is selected until one is tapped.

    Observed 2026-12-15 (frame 0135): Electro Wizard at ~(350,550) and Mega Knight at ~(650,550), game then prints
    「請先選擇卡牌」 if the timer expires with no pick - i.e. the bot played the stage with no choice made, which is one
    reason the campaign gold score was ~0.

    Identity of the two options is not read here (that needs the open-vocabulary matcher); the left option is taken,
    deterministically, and the choice is logged so the outcome can be attributed later.
    """
    texts = [t["text"] for t in toks]
    if not any("選擇您卡牌" in x or "請先選擇卡牌" in x for x in texts):
        return None
    # the two options sit side by side in the middle of the screen, between the 選擇 header and the countdown
    header = next((t for t in toks if "選擇您卡牌" in t["text"]), None)
    top = header["y1"] if header else 0
    # Run 18 tapped (210, 824) six times per draft and the draft simply expired - 824 is the countdown/label strip, not
    # a card. The two options live in the mid-screen band (frame 0135: Electro Wizard ~(350,550), Mega Knight ~(650,550)),
    # so only tokens inside that band count; otherwise fall back to the measured left-option centre.
    cand = [t for t in toks if t["y0"] > max(top, 380) and t["y0"] < 720 and (t["y1"] - t["y0"]) < 200
            and (t["x1"] - t["x0"]) < 400
            and "秒" not in t["text"] and "離對戰" not in t["text"] and "還有" not in t["text"]
            and "選擇" not in t["text"]]
    if not cand:
        return (350, 550)
    left = min(cand, key=lambda t: t["x0"])
    return _center(left)


REWARD_GOLD_BOX = (517, 1007)      # frame 0119: boxes x 181-380 / 418-617, y 909-1106
REWARD_CHEST_BOX = (281, 1007)


def reward_pick_target(toks):
    """Result screen: 「獎勵」 offers two boxes (a chest and a gold amount, e.g. 375) and a ~30 s clock.

    Measured 2026-12-15 (frames 0119-0126): the bot tapped 確定 repeatedly without selecting a box, the counter ran down
    and the game printed 「時間到，沒有禮物代幣」 - the reward pick expired every single match. Tapping 確定 alone leaves
    the choice unlocked. This returns the centre of the box that shows a number (the gold option), which is the one
    that can be addressed without reading the chest art.
    """
    texts = [t["text"] for t in toks]
    joined = " ".join(texts)
    if "獎勵" not in joined and "對方已選擇" not in joined:
        return None
    if "時間到" in joined:
        return None                      # already lost this pick; nothing to answer
    # str.isdigit() is True for circled digits too, so OCR token "①1" passed the test and int() raised ValueError,
    # killing run 38 mid-match. Require ASCII digits.
    box = next((t for t in toks
                if re.fullmatch(r"[0-9]+", (t["text"] or "").strip())
                and 100 <= int(t["text"].strip()) <= 5000), None)
    if box is not None:
        return _center(box)
    # Measured on frames 0119-0127 (docs/CAMPAIGN-REWARD.md): OCR reads the 375 amount in only 1 of 7 pick screens, so a
    # token-only rule misses six of them. The boxes are fixed geometry; prefer the gold one (fixed 375, no chest RNG).
    return REWARD_GOLD_BOX


def leave_dialog_target(toks):
    """「離開這個回合？」 pops over the result screen; 離開 forfeits the token, 留下 keeps it. Always tap 留下."""
    texts = [t["text"] for t in toks]
    if not any("離開這個回合" in x or "你還沒有鎖定選擇" in x for x in texts):
        return None
    stay = next((t for t in toks if "留下" in t["text"]), None)
    return _center(stay) if stay else None
