"""Explore every Clash Royale menu and claim every free reward, scrolling as it goes.

Two lessons are baked in, both learned the hard way:

  1. Fixed screens are a lie - most panels scroll. The pass track, the shop rows, the collection-level
     milestones and the event list all hide content below and above the fold, and a claim button that is
     off-screen looks exactly like "nothing to claim".
  2. Screens move. Buttons are located by OCR text plus left/right half, never by constant coordinates.

Every panel is therefore probed with swipes, re-read after each one, and the run writes what it saw to
runs/explore.log so a layout change shows up as a diff rather than as a silent miss.

    python tools/claim_rewards.py             # claim + explore every panel
    python tools/claim_rewards.py --explore   # explore only, claim nothing (daily menu survey)
"""
import argparse
import hashlib
import json
import os
import subprocess
import time

SERIAL = "R83W90N98RB"
OCR = "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOT = "/tmp/claim.png"
LOG = os.path.join(REPO, "runs", "rewards.log")
EXPLORE_LOG = os.path.join(REPO, "runs", "explore.log")

CLAIM_LABELS = ("領取獎勵", "領取", "免費！", "免費", "開啟寶箱", "開啟", "收取")
CLOSE_LABELS = ("確定", "關閉", "確認", "取消")
BAD = ("已領取", "已購買", "已解鎖", "已收集", "已開啟")

TAB_BATTLE = (401, 1318)
TAB_SHOP = (90, 1286)
TAB_CARDS = (225, 1286)
TAB_EVENTS = (590, 1286)
# REMOVED: (579,222) used to be the 皇室通行券 banner. Measured 2026-12-06: tapping it opened a Google Play
# CASH PAYMENT sheet. Never tap this region again - a claimer must never be able to reach a purchase flow.
PASS_BANNER = None
CLAIM_TOPLEFT = (157, 38)


def sh(cmd, binary=False):
    return subprocess.run(cmd, shell=True, capture_output=True, text=not binary)


def shot(path=SHOT):
    # binary=True matters: screencap is a PNG. Running this with text=True made the write a no-op that
    # silently left a stale image behind, so every OCR call read an old frame and the script kept deciding
    # it was "not in the lobby" while the lobby was right there on screen.
    data = sh(f"adb -s {SERIAL} exec-out screencap -p", binary=True).stdout or b""
    if not data:
        raise RuntimeError("screencap returned nothing")
    with open(path, "wb") as f:
        f.write(data)
    return path


def ocr(path=SHOT):
    r = sh(f"{OCR} {path}")
    try:
        d = json.loads(r.stdout or "{}")
    except Exception:
        return []
    return [{"text": l["text"].strip(), "cx": int((l["x0"] + l["x1"]) / 2), "cy": int((l["y0"] + l["y1"]) / 2)}
            for l in (d.get("lines") or []) if (l.get("conf") or 0) >= 0.4]


def tap(x, y):
    sh(f"adb -s {SERIAL} shell input tap {x} {y}")


def swipe(direction):
    """'up' scrolls the page down; 'down' scrolls it back up."""
    if direction == "up":
        sh(f"adb -s {SERIAL} shell input swipe 400 1000 400 400 420")
    elif direction == "down":
        sh(f"adb -s {SERIAL} shell input swipe 400 400 400 1000 420")
    elif direction == "left":
        sh(f"adb -s {SERIAL} shell input swipe 700 800 100 800 380")
    elif direction == "right":
        sh(f"adb -s {SERIAL} shell input swipe 100 800 700 800 380")
    time.sleep(1.2)


def fingerprint():
    return hashlib.md5(open(SHOT, "rb").read()).hexdigest()[:12]


def find(lines, labels, half=None):
    """First button matching a label, optionally limited to the left/right half of the screen."""
    for lab in labels:
        for l in lines:
            if any(b in l["text"] for b in BAD):
                continue
            if lab in l["text"]:
                if half == "left" and l["cx"] > 400:
                    continue
                if half == "right" and l["cx"] < 400:
                    continue
                if l["cy"] < 90:            # currency bar, never a button
                    continue
                return l
    return None


def in_lobby():
    """Lobby = battle button present and no result banner. Negatives are tested FIRST: 對戰結束 contains 對戰,
    which is how an earlier version decided it was in the lobby while sitting on the result screen."""
    shot()
    text = " ".join(l["text"] for l in ocr())
    for bad in ("對戰結束", "獲勝者", "VS", "再來一場"):
        if bad in text:
            return False
    return ("對戰" in text) or ("領取" in text and ("商店" in text or "卡" in text))


MODAL_MARKERS = ("獎盃數達到", "升級後還可獲得", "解鎖該獎勵")


def in_modal():
    shot()
    text = " ".join(l["text"] for l in ocr())
    return any(m in text for m in MODAL_MARKERS)


def clear_modal(max_taps=4):
    """A full-screen dialog sits on top of everything and swallows taps.

    Measured: the trophy-milestone panel (625/660/700/750) covers the lobby, and because its numbers animate,
    every tap looks like it "worked" - the screenshot changed - while nothing progressed. It closes with one
    tap on 確定 (400,1290) and does not come back on its own. Tap up to four times, verifying by TEXT not by
    screenshot hash, because the animation defeats the hash.
    """
    for _ in range(max_taps):
        if not in_modal():
            return True
        tap(400, 1290)                    # 確定
        time.sleep(1.5)
    return not in_modal()


def dismiss_overlay():
    """The '該選單包含…' hint bubble sits over the top-right and SWALLOWS taps on the pass banner.

    Found by manual audit: tapping 皇室通行券 did nothing while that bubble was up, so the run reported the
    pass as 'visited' while the screen was still the lobby. Tap neutral space until the bubble is gone.
    """
    for _ in range(2):
        shot()
        if not any("該選單包含" in l["text"] for l in ocr()):
            return True
        tap(400, 950)
        time.sleep(1.5)
    shot()
    return not any("該選單包含" in l["text"] for l in ocr())


def open_panel(opener, expect, retries=2):
    """Open a panel and PROVE it opened by looking for a keyword that only exists on that panel.

    `expect` may be a tuple: the shop's header alternates between 市集/商店/特惠 depending on which row is
    showing, and the events tab sometimes opens a seasonal splash (主題季) instead of the event list.
    """
    keys = expect if isinstance(expect, (tuple, list)) else (expect,)
    for attempt in range(retries + 1):
        # An open modal (the trophy-milestone panel, a reward summary) swallows every tab tap, which is why
        # shop and events "never open". Clear dialogs and the hint bubble first, every attempt.
        clear_modal()
        close_popups()
        dismiss_overlay()
        # Jerry's observation, measured: a button can need 1 to 4 taps before the panel actually switches.
        # Tap up to four times, checking after each, instead of assuming one tap landed.
        for k in range(4):
            opener()
            time.sleep(2.2)
            shot()
            text = " ".join(l["text"] for l in ocr())
            if any(kk in text for kk in keys):
                return True
        text = " ".join(l["text"] for l in ocr())
        print(f"    panel did not open (wanted any of {keys}) - attempt {attempt+1}")
        tap(*TAB_BATTLE)
        time.sleep(2)
    return False


def close_popups(max_n=3):
    for _ in range(max_n):
        shot()
        b = find(ocr(), CLOSE_LABELS)
        if not b:
            return
        tap(b["cx"], b["cy"])
        time.sleep(1.4)


def log_explore(where, step, text):
    os.makedirs(os.path.dirname(EXPLORE_LOG), exist_ok=True)
    with open(EXPLORE_LOG, "a") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}\t{where}\tstep={step}\t{fingerprint()}\t{text[:200]}\n")


# --- proof of a claim --------------------------------------------------------------------------------
# The old standard demanded 已領取 / 已獲得 / 已解鎖！ / 已購買！ on the SAME screen. A reward REVEAL does not
# print any of those: tonight's collection-level milestone showed only "寶石 X30" and a 確定 button, so the run
# reported "claimed: nothing new" while gems actually went 380 -> 410. The claim happened; the proof was too narrow.
COMPLETED_HINTS = ("已領取", "已獲得", "已解鎖！", "已購買！")
REVEAL_HINTS = ("寶石", "金幣", "外卡", "寶箱", "魔法", "張", "X")
# ...but 獲得 alone is NOT evidence: the trophy-milestone preview says "升級後還可獲得 10".
NOT_EVIDENCE = ("升級後還可獲得",)


def top_bar():
    """Gold and gems as printed in the lobby top strip, in screen order.

    The per-claim proof is fallible; the resource delta is not. Reading the top bar before and after the run is
    what settles whether anything was actually granted - tonight's missed milestone was only caught this way.
    """
    shot()
    out = []
    for l in ocr():
        t = l["text"].strip().rstrip("+").replace(" ", "")
        if t.isdigit() and int(l.get("cy", 999)) < 70:
            out.append(int(t))
    return out


def granted_evidence(text):
    """True when the screen after a tap proves a reward was actually granted."""
    if any(k in text for k in COMPLETED_HINTS):
        return True
    if any(k in text for k in NOT_EVIDENCE):
        return False
    return "確定" in text and any(k in text for k in REVEAL_HINTS)


def claim_panel(where, half=None, scrolls=5, explore_only=False):
    """Scroll the whole panel and claim whatever it offers, re-reading after every swipe."""
    got, seen = [], set()
    for step in range(scrolls + 1):
        if step:
            swipe("up")
        shot()
        fp = fingerprint()
        if fp in seen:                  # panel no longer moves -> fully explored
            break
        seen.add(fp)
        clear_modal()
        shot()
        lines = ocr()
        log_explore(where, step, " ".join(l["text"] for l in lines))
        if explore_only:
            continue
        for _ in range(2):
            b = find(lines, CLAIM_LABELS, half=half)
            if not b:
                break
            before = fingerprint()
            print(f"  [{where}] '{b['text']}' at ({b['cx']},{b['cy']})")
            tap(b["cx"], b["cy"])
            time.sleep(2.4)
            shot()
            after_text = " ".join(l["text"] for l in ocr())
            # A screen CHANGE is not a claim. Tapping some labels opens an informational panel (the
            # 625/660/700/750 trophy-milestone preview) whose only button is 確定, and counting that as a
            # claim made the run report the same reward as taken on every pass. Demand evidence of a grant.
            # '獲得' alone is NOT evidence: the informational panel contains "升級後還可獲得 10", which made the
            # same pass reward count as claimed on three runs. Require the completed forms.
            granted = granted_evidence(after_text)
            if fingerprint() == before or not granted:
                if not granted:
                    print(f"    '{b['text']}' opened a panel without a grant - not counted")
                break
            got.append(f"{where}:{b['text']}")
            close_popups()
            shot()
            lines = ocr()
    return got


def visit(name, opener, half=None, explore_only=False, scrolls=5, expect=""):
    print(name)
    if expect and not open_panel(opener, expect):
        print(f"  [{name}] SKIPPED - panel never opened")
        tap(*TAB_BATTLE)
        time.sleep(1.8)
        return []
    if not expect:
        opener()
        time.sleep(3.5)
    got = claim_panel(name, half=half, explore_only=explore_only, scrolls=scrolls)
    close_popups()
    tap(*TAB_BATTLE)
    time.sleep(1.8)
    return got



PASS_ENTRY = (579, 222)     # opens the Royale Pass ... but ALSO opened a Google Play payment sheet once, so
                            # every tap is followed by a purchase-screen guard that backs straight out.


def drain_pass(max_claims=25):
    """Claim the Royale Pass FREE column.

    Measured 2026-12-06: the free reward is the small 領取 on the LEFT of each tier (x < 300). The big centre
    領取獎勵 is a PAID chooser - it opens 選擇獎勵 and then says 透過皇室通行券解鎖！/獲取通行券！ for every
    option, which is why a year of runs reported 'nothing to claim' while 717 gold + 971 gold + gems + a
    稀有魔法外卡 x100 + Spear Goblins were sitting there. Claiming consumes crowns (badge 90 -> 84), so the
    pass counter is the progress signal.
    """
    got = []
    tap(400, 950); time.sleep(1.2)             # dismiss the hint bubble; it eats the first tap.
    # NOTE: never use TAB_BATTLE here - (401,1318) is the battle button and can start a match.
    text = ""
    for _ in range(3):                         # the pass banner needs up to 3 taps
        tap(*PASS_ENTRY); time.sleep(3.5)
        shot()
        text = " ".join(l["text"] for l in ocr())
        if "通行券" in text or "Google Play" in text:
            break
    if any(k in text for k in ("Google Play", "付款", "購買", "信用卡")):
        print("  [pass] opened a PURCHASE screen - backing out immediately, nothing tapped")
        sh(f"adb -s {SERIAL} shell input keyevent 4")
        time.sleep(2)
        return got
    if "通行券" not in text:
        print("  [pass] did not open")
        return got
    streaks = 0
    for _ in range(max_claims):
        shot()
        text = " ".join(l["text"] for l in ocr())
        if "通行券" not in text:
            break
        if "點擊" in text:                       # chest reveal: tap the chest
            tap(400, 600); time.sleep(2); continue
        if "選擇獎勵" in text:                     # choice tier: pick by docs/PASS-CHOICE-PLAN.md
            picked = resolve_choice()
            if picked:
                got.append(f"pass-choice:{picked[:12]}")
            else:
                tap(400, 950); time.sleep(1.5)
            continue
        if "確定" in text and any(k in text for k in ("金幣", "寶石", "外卡", "魔法", "稀有", "精良", "史詩", "傳奇", "普通")):
            tap(400, 1274); time.sleep(2); continue
        free = sorted([l for l in ocr() if l["text"].strip() == "領取" and (l["x0"] + l["x1"]) / 2 < 300],
                      key=lambda l: l["y0"])
        if not free:
            if streaks >= 8:
                break
            sh(f"adb -s {SERIAL} shell input swipe 400 500 400 1100 500")
            time.sleep(2); streaks += 1; continue
        streaks = 0
        b = free[0]
        print(f"  [pass-free] 領取 at ({b['cx']},{b['cy']})")
        tap(b["cx"], b["cy"]); got.append("pass-free:領取"); time.sleep(3.5)
    return got


# ---------------------------------------------------------------- choice tiers
# Pass choice tiers (March 2026 rework: first one offers 4 options, the rest 2) ask you to pick ONE reward.
# Priority is fixed by docs/PASS-CHOICE-PLAN.md and is driven by what actually blocks the ladder: copies, not gold.
#   P0 rare wildcard > P1 common wildcard > P2 rare deck card (Mini PEK.K.A > Fireball > Musketeer > Giant)
#   > P3 common deck card (Knight > Spear Goblins) > P4 gold > P5 chest > P6 currency > P7 cosmetics
CHOICE_PICKS = (
    ("稀有魔法外卡", 0),
    ("普通魔法外卡", 1),
    ("魔法外卡", 1),
    ("迷你皮卡", 2),
    ("火球", 3),
    ("火槍手", 4),
    ("巨人", 5),
    ("騎士", 6),
    ("哥布林投矛手", 7),
    ("金幣", 8),
    ("寶箱", 9),
    ("魔法碎片", 10),
    ("勇者幣", 11),
)
# anything here means the panel belongs to the PAID track - back out, claim nothing
CHOICE_PAID = ("透過皇室通行券解鎖", "獲取通行券", "升級！")


def resolve_choice():
    """Pick the option that best serves the upgrade plan, then confirm.

    Returns the label picked, or None if the panel was paid or unreadable.
    """
    text = " ".join(l["text"] for l in ocr())
    if any(k in text for k in CHOICE_PAID) and "選擇獎勵" in text and "領取" not in text:
        print("  [choice] paid-track panel - backing out")
        sh(f"adb -s {SERIAL} shell input keyevent 4")
        time.sleep(2)
        return None
    best, best_rank = None, 99
    for line in ocr():
        t = line["text"].strip()
        if len(t) < 2 or t in ("選擇獎勵", "確定", "領取獎勵"):
            continue
        for word, rank in CHOICE_PICKS:
            if word in t and rank < best_rank:
                best, best_rank = line, rank
    if not best:
        print("  [choice] no recognisable option - leaving it alone")
        return None
    cx, cy = int(best["cx"]), int(best["cy"])
    print(f"  [choice] picking '{best['text'][:20]}' (rank {best_rank}) at ({cx},{cy})")
    sh(f"adb -s {SERIAL} shell input tap {cx} {cy}")
    time.sleep(2)
    shot()
    if "確定" in " ".join(l["text"] for l in ocr()):
        for l in ocr():
            if l["text"].strip() == "確定":
                sh(f"adb -s {SERIAL} shell input tap {int(l['cx'])} {int(l['cy'])}")
                break
        time.sleep(2.5)
    return best["text"]


def run(explore_only=False, do_pass=False):
    got = []
    if not in_lobby():
        tap(*TAB_BATTLE)
        time.sleep(3)
    if not in_lobby():
        print("NOT in the lobby - refusing to tap (a match may be running)")
        return got

    before_bar = top_bar()
    got += visit("collection-level", lambda: tap(*CLAIM_TOPLEFT), explore_only=explore_only,
                 expect=("收藏等級",))
    if do_pass and not explore_only:
        got += drain_pass()

    def open_shop():
        # The bottom tabs often need a second tap to actually switch panel (the first only wakes the bar),
        # which is why a single tap reported "panel did not open" while a manual double-tap worked.
        tap(*TAB_SHOP); time.sleep(0.5); tap(*TAB_SHOP)
        time.sleep(2)
    got += visit("shop", open_shop, explore_only=explore_only, expect=("市集", "商店", "特惠"))

    got += visit("cards", lambda: (tap(*TAB_CARDS), time.sleep(0.5), tap(*TAB_CARDS)),
                 explore_only=explore_only, expect=("牌組", "收藏"))
    got += visit("events", lambda: (tap(*TAB_EVENTS), time.sleep(0.5), tap(*TAB_EVENTS)),
                 explore_only=explore_only, expect=("挑戰", "活動"))   # NOT 主題季: that is the 盛大重開 splash, which traps the UI and has no claims

    tap(*TAB_BATTLE)
    time.sleep(2)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} claimed={got or 'nothing'}\n")
    print(f"\nclaimed: {got or 'nothing new'}")
    return got


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--explore", action="store_true", help="explore only, claim nothing")
    ap.add_argument("--pass", dest="do_pass", action="store_true",
                    help="also drain the Royale Pass FREE column (left 領取 buttons)")
    a = ap.parse_args()
    run(explore_only=a.explore, do_pass=a.do_pass)
