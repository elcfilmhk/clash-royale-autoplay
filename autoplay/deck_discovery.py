"""Deck discovery for random-deck modes (campaign).

The campaign hands out a different deck every stage, and there is no deck screen to read: the hand is pure
art.  We therefore match each hand slot against ALL shipped card assets (open vocabulary), keep the per-slot
top-1 and its margin over the runner-up, and accumulate those votes over the frames of one match.  The
cards that keep winning across frames are the deck.

The margin is not decorative.  On the 16-slot labelled fixture, every slot with margin >= 0.05 was correct
(11/11), while all four wrong slots had margin < 0.02 (dimmed/unaffordable crops); one correct slot sat at
0.042.  `CONFIDENT_MARGIN` encodes that measured bar so callers can tell a real sighting from a guess.
"""
import os

import cv2
import numpy as np
from PIL import Image

from . import cards_hist
from .senses import HAND_HH, HAND_HW, SLOTS

CONFIDENT_MARGIN = 0.05        # measured on docs/evidence/hand_decoder (see module docstring)
DEFAULT_MIN_MARGIN = 0.02      # votes below this are still recorded? no: rejected as too ambiguous

_DEFAULT_TPL = None


def _default_templates():
    global _DEFAULT_TPL
    if _DEFAULT_TPL is None:
        _DEFAULT_TPL = cards_hist.build_art_from()
    return _DEFAULT_TPL


def _as_pil(frame):
    if isinstance(frame, Image.Image):
        return frame.convert("RGB")
    if isinstance(frame, np.ndarray):
        return Image.fromarray(frame.astype(np.uint8)).convert("RGB")
    if isinstance(frame, (str, bytes, os.PathLike)):
        return Image.open(frame).convert("RGB")
    raise TypeError(f"unsupported frame type: {type(frame)!r}")


def _slot_edge_energy(arr, cx, cy):
    """Mean Sobel magnitude of a hand slot; empty cards are a flat backplate (~4-5, real cards 50-75)."""
    patch = arr[cy - HAND_HH:cy + HAND_HH, cx - HAND_HW:cx + HAND_HW]
    if patch.size == 0:
        return 0.0
    grey = cv2.cvtColor(patch, cv2.COLOR_RGB2GRAY)
    gx = cv2.Sobel(grey, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(grey, cv2.CV_32F, 0, 1, ksize=3)
    return float(np.mean(np.hypot(gx, gy)))


def discover_deck(frames, templates=None, top_k=8, min_margin=DEFAULT_MIN_MARGIN,
                  confident_margin=CONFIDENT_MARGIN, empty_edge=18.0, max_frames=None):
    """Identify the deck seen across a handful of battle frames from one match.

    Parameters
    ----------
    frames : iterable of paths / PIL images / RGB arrays
    templates : optional list from cards_hist.build_art_from(names); None = all 120 assets
    top_k : number of card identities to return (a deck is 8 cards)
    min_margin : reject a slot top-1 whose lead over the runner-up is below this (ambiguous read)
    confident_margin : margin at/above which a sighting counts as confident (calibrated on the fixture)
    empty_edge : slot edge-energy below which the slot is treated as EMPTY and not scored
    max_frames : stop after this many frames (useful for the "how many frames do I need" question)

    Returns
    -------
    dict:
      cards : top-k identities sorted by votes then total margin, each with
              {name, votes, frames, rate, mean_margin, max_margin, mean_score,
               confident_votes, confidence}
      frames : frames processed
      slots_scored : non-empty hand slots scored
      observations : slot observations accepted (margin >= min_margin)
      rejected : observations rejected for low margin
      distinct : number of distinct cards seen (all accepted, not just top-k)
      confidence : accepted observations with margin >= confident_margin / accepted
      mean_margin : mean margin over accepted observations
      per_frame : [{frame, cards: [{slot, name, margin, score, confident}]}]
    """
    tpl = _default_templates() if templates is None else templates
    if not tpl:
        raise ValueError("empty template set")
    names = [t[0] for t in tpl]
    centres = [cx for cx, _ in SLOTS]
    cy = SLOTS[0][1]

    stats = {}
    n_frames = 0
    slots_scored = 0
    accepted = 0
    rejected = 0
    confident = 0
    margins_seen = []
    per_frame = []

    for frame in frames:
        if max_frames is not None and n_frames >= max_frames:
            break
        pil = _as_pil(frame)
        arr = np.asarray(pil)
        if arr.ndim != 3 or arr.shape[2] < 3:
            raise ValueError("frame must be an RGB image")
        n_frames += 1

        S = cards_hist.score_matrix_art(pil, tpl, centres, cy, HAND_HW, HAND_HH)
        frame_cards = []
        for i, (cx, _) in enumerate(SLOTS):
            if _slot_edge_energy(arr, cx, cy) < empty_edge:
                continue
            slots_scored += 1
            row = S[i]
            order = np.argsort(row)[::-1]
            j1 = int(order[0])
            s1 = float(row[j1])
            s2 = float(row[order[1]]) if len(order) > 1 else 0.0
            margin = s1 - s2
            if margin < min_margin:
                rejected += 1
                continue
            accepted += 1
            is_conf = margin >= confident_margin
            confident += int(is_conf)
            margins_seen.append(margin)
            name = names[j1]
            st = stats.setdefault(name, {"votes": 0, "frames": 0, "sum_margin": 0.0,
                                         "max_margin": -1e9, "sum_score": 0.0,
                                         "confident_votes": 0})
            st["votes"] += 1
            st["frames"] += 1
            st["sum_margin"] += margin
            st["max_margin"] = max(st["max_margin"], margin)
            st["sum_score"] += s1
            st["confident_votes"] += int(is_conf)
            frame_cards.append({"slot": i, "name": name, "score": round(s1, 4),
                                "margin": round(margin, 4), "confident": bool(is_conf)})

        per_frame.append({"frame": n_frames, "cards": frame_cards})

    ranked = []
    for name, st in stats.items():
        votes = st["votes"]
        ranked.append({
            "name": name,
            "votes": votes,
            "frames": st["frames"],
            "rate": round(votes / max(1, n_frames), 3),
            "mean_margin": round(st["sum_margin"] / votes, 4),
            "max_margin": round(st["max_margin"], 4),
            "mean_score": round(st["sum_score"] / votes, 4),
            "confident_votes": st["confident_votes"],
            "confidence": round(st["confident_votes"] / votes, 3),
        })
    ranked.sort(key=lambda c: (c["votes"], c["mean_margin"]), reverse=True)

    return {
        "cards": ranked[:top_k],
        "frames": n_frames,
        "slots_scored": slots_scored,
        "observations": accepted,
        "rejected": rejected,
        "distinct": len(ranked),
        "confidence": round(confident / accepted, 3) if accepted else 0.0,
        "mean_margin": round(float(np.mean(margins_seen)), 4) if margins_seen else 0.0,
        "per_frame": per_frame,
    }


def frames_until_distinct(frames, k=4, **kwargs):
    """How many frames it took, cumulatively, to have k distinct confident card identities.

    Returns (frames_needed or None, discovery_result_at_that_point).  None means the sequence never reached
    k distinct cards.  Keeps the same defaults as discover_deck (a vote counts when margin >= min_margin;
    "distinct" here means confident votes, because low-margin top-1s are guesses on the fixture).
    """
    kwargs.setdefault("top_k", 120)
    kwargs.setdefault("max_frames", None)
    res = discover_deck(frames, **kwargs)
    seen = set()
    for pf in res["per_frame"]:
        for card in pf["cards"]:
            if card["confident"]:
                seen.add(card["name"])
        if len(seen) >= k:
            return pf["frame"], sorted(seen)
    return None, sorted(seen)
