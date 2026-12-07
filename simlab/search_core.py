"""The one placement score, shared by the offline lab and the live planner.

Why this module exists: the survivability term was added to `simlab/search_policy.py` and reported as the
H1 result, but the device path (`autoplay/cell_planner.py`) kept its own copy of the score and never got the
term. The v6.8.0 live series therefore measured the *old* score while being documented as the new one. One
implementation, imported by both callers, makes that class of drift impossible.

Score, over a short horizon (~3 s):

    3 * (enemy tower HP removed - our tower HP removed)
  + 0.15 * (our troop HP - their troop HP)      -- board presence
  + 0.5  * our troop HP still alive at horizon  -- survivability

Tower damage stays dominant; the survivability term is what stops "walk forward and die" from being free
(measured live in v6.4.0: every card to one forward cell, 0 damage dealt, 0W/1L).
"""
import json

import royalesim

HORIZON = 60                     # ticks rolled forward (60 = 3 s at 20 Hz)
W_DAMAGE = 3.0
W_PRESENCE = 0.15
W_SURVIVAL = 0.5

_FIELDS = royalesim.ENTITY_FIELDS


class Roller:
    """A reusable worker battle used only to replay snapshots."""

    def __init__(self):
        self.b = royalesim.Battle(card_names=None, slot_of_k=[[0, 1, 2], [0, 1, 2]])

    def score(self, blob, team, slot, x, y, horizon=HORIZON):
        return score_play(self.b, blob, team, slot, x, y, horizon)

    @staticmethod
    def troop_hp(b, mine):
        return troop_hp(b, mine)

    @staticmethod
    def towers(b):
        return towers(b)


def towers(b):
    st = json.loads(b.state_json())
    return [p["tower_hp"] for p in st["players"]][:2]


def troop_hp(b, mine):
    """(our troop HP, their troop HP) at the current point of the battle."""
    st = json.loads(b.state_json())
    us = them = 0.0
    for e in st["entities"]:
        d = dict(zip(_FIELDS, e))
        if d["card_id"] < 0:              # towers / placeholders
            continue
        if d["team"] == mine:
            us += d["hp"]
        else:
            them += d["hp"]
    return us, them


def score_play(b, blob, team, slot, x, y, horizon=HORIZON):
    """Load `blob` into `b`, deploy (team, slot) at (x, y) in sim units, roll, and score."""
    b.load(blob)
    before = towers(b)
    try:
        b.step([(team, slot, x, y)], 1)
    except Exception:
        return None
    if horizon > 1:
        b.step([], horizon - 1)
    after = towers(b)
    mine = 0 if team == 0 else 1
    dealt = sum(before[1 - mine]) - sum(after[1 - mine])
    lost = sum(before[mine]) - sum(after[mine])
    hp_us, hp_them = troop_hp(b, mine)
    presence = hp_us - hp_them
    survived = max(0.0, hp_us)
    return W_DAMAGE * (dealt - lost) + W_PRESENCE * presence + W_SURVIVAL * survived


def distinct_cells(cells, radius=1.2):
    """Dedupe candidate cells that are within `radius` tiles of an already-kept cell."""
    out = []
    for cx, cy in cells:
        if all((cx - ax) ** 2 + (cy - ay) ** 2 >= radius ** 2 for ax, ay in out):
            out.append((cx, cy))
    return out
