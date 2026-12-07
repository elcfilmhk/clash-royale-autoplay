"""Read the opponent's strength from a battle frame, and keep our own rating in step.

Why this exists: `runs/results.jsonl` recorded our own `trophy_delta` and nothing about the opponent. So every
past match knows whether we won, but not whether winning was *expected* — beating a 200-cup player and beating a
2,000-cup player produced identical rows. That makes "is this loss reasonable?" unanswerable after the fact.

Clash Royale puts the opponent's cup count in the top bar next to their name for the whole match, so one OCR read
per match is enough. Our own rating is not shown in battle, so it is carried as an anchor read from the lobby
plus the recorded deltas.

Parsing is deliberately strict: a cup count is 2-4 plain digits in the top band, and anything that could be a
timer, a crown count, gold or a card count is rejected. A wrong number in the dataset is worse than a missing one.
"""

CUP_MIN = 30          # nobody below this can be matched; also rejects "2" crown counters and "+1" style noise
CUP_MAX = 9999        # ladder ratings are four digits; longer strings are tags or OCR noise
TOP_BAND = 170        # the HUD strip holding the opponent's name and cups, in screen pixels
LOBBY_CUP_X = (250, 550)
LOBBY_CUP_Y = (240, 340)


def _digits(text):
    """A cup count as plain digits, or None. Rejects timers, decimals, signs and unit suffixes."""
    t = str(text).strip()
    if not t or not t.isdigit():
        return None
    if len(t) < 2 or len(t) > 4:      # 1 digit is a crown counter; 5+ digits are tags or OCR noise
        return None
    v = int(t)
    if v < CUP_MIN or v > CUP_MAX:
        return None
    return v


def trophies_from_lines(lines):
    """Pick the opponent's cup count out of OCR lines.

    `lines` is an iterable of mappings or tuples carrying text and a y coordinate. Mappings are expected to use
    the vision_ocr shape (text, conf, x0, y0, x1, y1); tuples may be (text, y) or (text, conf, x0, y0, x1, y1).

    Selection rule: among candidates in the top band, take the one nearest the top of the screen. In the HUD the
    cup count sits under the opponent's name, above everything else numeric, so "nearest the top" is the
    opponent's cups rather than a tower count or a card cost.
    """
    best = None
    for ln in lines:
        if isinstance(ln, dict):
            text = ln.get("text")
            y0 = ln.get("y0")
            conf = ln.get("conf", 1.0)
        else:
            seq = tuple(ln)
            text = seq[0]
            if len(seq) == 2:
                y0, conf = seq[1], 1.0
            else:
                y0, conf = seq[3], seq[1]
        if text is None or y0 is None:
            continue
        if conf is not None and conf < 0.35:      # low-confidence OCR is how "+30" became a trophy count before
            continue
        if float(y0) > TOP_BAND:
            continue
        v = _digits(text)
        if v is None:
            continue
        if best is None or float(y0) < best[0]:
            best = (float(y0), v)
    return None if best is None else best[1]


def our_trophies_from_lines(lines):
    """Read our lobby cup count, or None when the frame is missing or ambiguous.

    The lobby cup count sits beside the trophy icon in the centre of the screen. Restricting both axes excludes
    the top resource strip, the player tag on the left and Pass progress on the right. If two different plausible
    values remain, return None rather than choosing one.
    """
    values = set()
    for ln in lines:
        if not isinstance(ln, dict):
            continue
        text = ln.get("text")
        conf = ln.get("conf", 1.0)
        x0, x1 = ln.get("x0"), ln.get("x1")
        y0 = ln.get("y0")
        if text is None or None in (x0, x1, y0):
            continue
        if conf is not None and conf < 0.6:
            continue
        cx = (float(x0) + float(x1)) / 2
        if not LOBBY_CUP_X[0] <= cx <= LOBBY_CUP_X[1]:
            continue
        if not LOBBY_CUP_Y[0] <= float(y0) <= LOBBY_CUP_Y[1]:
            continue
        value = _digits(text)
        if value is not None:
            values.add(value)
    return values.pop() if len(values) == 1 else None


def reading(trophies, source="hud", conf=None):
    """A record shaped for results.jsonl. `None` when nothing readable was found — never a guess."""
    if trophies is None:
        return {"opp_trophies": None, "opp_trophies_source": source if conf else None}
    return {"opp_trophies": int(trophies), "opp_trophies_source": source}


def our_rating(anchor, deltas):
    """Reconstruct our rating through a series from one anchor plus the recorded per-match deltas.

    The lobby shows our cups once; every match records its delta. Any match with an unreadable delta (None, or
    the string None) breaks the chain from that point, and the caller gets an anchor_broken flag rather than a
    silently drifting number.
    """
    cur = anchor
    out = []
    broken = False
    for d in deltas:
        if cur is None or d is None or (isinstance(d, str) and not d.strip().lstrip("+-").isdigit()):
            broken = True
            cur = None                     # the chain is broken: later readings would be invented, not reconstructed
            out.append(None)
            continue
        cur = cur + int(str(d).replace("+", ""))
        out.append(cur)
    return out, broken


def gap_bucket(delta):
    """How far the opponent was above or below us, bucketed for reporting.

    Buckets are deliberately coarse: at n in the dozens, anything finer is noise dressed as signal.
    """
    if delta is None:
        return "unknown"
    if delta <= -500:
        return ">=500 below"
    if delta <= -150:
        return "150-500 below"
    if delta < 150:
        return "within 150"
    if delta < 500:
        return "150-500 above"
    return ">=500 above"


# ---- frame reading ---------------------------------------------------------------------------------
import json as _json
import os as _os
import subprocess as _sp

OCR_BIN = _os.environ.get("CRA_OCR_BIN", "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr")


def read_frame(path, timeout=8):
    """OCR one frame and return the opponent's cups, or None.

    Never raises: a missing OCR binary or a junk read must degrade to "unknown" rather than take down a match.
    """
    if not _os.path.exists(OCR_BIN):
        return None
    try:
        out = _sp.run([OCR_BIN, str(path)], capture_output=True, text=True, timeout=timeout)
        data = _json.loads(out.stdout or "{}")
    except Exception:
        return None
    return trophies_from_lines(data.get("lines") or [])


def save_frame(img, path):
    """Write a frame for the OCR binary. Returns the path, or None if PIL is unavailable."""
    try:
        from PIL import Image as _Image
        _Image.fromarray(img).save(path)
        return path
    except Exception:
        return None
