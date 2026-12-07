"""Cell planner: the rules choose the card, the simulator chooses where to put it.

Geometry warning (this cost one live match, 0-14667): **the simulator's y axis is inverted relative to the
screen.** In RoyaleSim team 0 sits at low y — `tower_positions()` puts our king at y≈3 tiles and our princess
towers at y≈6.5 — while on screen our side is the *bottom* (y≈900 px). Feeding screen tiles straight into the
sim put cards in the wrong half, `check_deploy` rejected them, and the fallback cell was used for every
deploy. `to_sim()`/`to_screen()` are the only places that convert.

Legality: `check_deploy(team, slot, x, y)` returns **0 when legal**, non-zero otherwise (6 = river band,
8 = opponent's half). It is not a boolean.

Two failures this file is written against:

1. **The score and the device drifted.** v6.8.0 was documented as scoring survivability, but this module had
   its own copy of the score without that term; the live series therefore tested the old score. The score now
   comes from `simlab/search_core.py`, the same code the offline lab imports.
2. **Single-cell collapse.** Every v6.8.0 deploy went to (200,837) — the first candidate — because the four
   fixed cells tie exactly for a cycle deploy and "first score wins" kept the first one. Candidates are now
   role/lane based (corpus medians: ranged at the back, tanks at the river), deduped, and ties are broken by
   recency instead of list order, so a tie can no longer pin every card to one cell.

Measured: `live_state.build()` 38 ms, 60 simulated ticks 0.5 ms, eight candidates ≈ 50-90 ms.

    CRA_SEARCH_CELLS=1 python -m autoplay --version v6.10 ...   # or strategy.search_cells
    CRA_PLANNER_LEGACY=1 ...                                     # the v6.8.0 behaviour, for A/B only
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "simlab"))
import royalesim  # noqa: E402

import sim as S  # noqa: E402
import search_core  # noqa: E402
from cr.contract import ARENA_H, ARENA_W, screen_to_tile, tile_to_screen  # noqa: E402
from . import live_state  # noqa: E402

HORIZON = int(os.environ.get("CRA_SEARCH_HORIZON", str(search_core.HORIZON)))
TILES_X, TILES_Y = float(ARENA_W), float(ARENA_H)
LEGACY = os.environ.get("CRA_PLANNER_LEGACY") == "1"
_worker = None

# Corpus medians (docs/PLACEMENT.md, own frame: y=0 our back wall, y=16 the river). Sim team 0 uses the
# same frame: our side is low y. Aliases cover both the catalogue name and the screen/OCR name.
ROLE_Y = {
    "Archer": 7.0, "Archers": 7.0, "Musketeer": 7.0,
    "Firecracker": 9.0,
    "Knight": 12.0, "Valkyrie": 12.0,
    "Minions": 13.0,
    "Giant": 14.0, "MiniPekka": 14.0, "Mini P.E.K.K.A": 14.0,
}
DEFAULT_ROLE_Y = 11.0
BACK_Y = 4.0
LANE_X = (5.0, 13.0)
SPELLS = ("Arrows", "Fireball")

# Anti-collapse bookkeeping, per match.
_usage = {}
_last = {"cell": None, "card": None}
_decisions = {"n": 0}


def reset_match():
    _usage.clear()
    _last["cell"] = None
    _last["card"] = None
    _decisions["n"] = 0


def plan_stats():
    return dict(usage=dict(_usage), last=dict(_last))


def to_sim(px, py):
    """Screen pixels -> sim tiles (y flipped: screen bottom is our side, sim low y is our side)."""
    return screen_to_tile(px, py)


def to_screen(tx, ty):
    px, py = tile_to_screen(tx, ty)
    return int(px), int(py)


def _score(blob, team, slot, x, y, horizon=HORIZON):
    """Score through the shared implementation (simlab/search_core.py)."""
    if _worker is None:
        _init_worker()
    return search_core.score_play(_worker, blob, team, slot, x, y, horizon)


def _legacy_score(blob, team, slot, x, y, horizon=HORIZON):
    """v6.8.0's score: no survivability term. Kept behind CRA_PLANNER_LEGACY for A/B measurement."""
    if _worker is None:
        _init_worker()
    b = _worker
    b.load(blob)
    before = search_core.towers(b)
    try:
        b.step([(team, slot, x, y)], 1)
    except Exception:
        return None
    b.step([], max(0, horizon - 1))
    after = search_core.towers(b)
    mine = 0 if team == 0 else 1
    dealt = sum(before[1 - mine]) - sum(after[1 - mine])
    lost = sum(before[mine]) - sum(after[mine])
    hp_us, hp_them = search_core.troop_hp(b, mine)
    return 3.0 * (dealt - lost) + 0.15 * (hp_us - hp_them)


def _init_worker():
    global _worker
    _worker = royalesim.Battle(card_names=None, slot_of_k=[[0, 1, 2], [0, 1, 2]])


def _lane_order(state):
    """Weakest enemy tower's lane first (bars: left if x<400), then the other lane."""
    bars = state.get("enemy_towers") or []
    if bars:
        left = min((b["w"] for b in bars if b["x"] < 400), default=None)
        right = min((b["w"] for b in bars if b["x"] >= 400), default=None)
        if left is not None and right is not None and left != right:
            return (LANE_X[0], LANE_X[1]) if left < right else (LANE_X[1], LANE_X[0])
    # Both lanes equivalent: rotate instead of always taking the left one, so a decided tie never turns
    # into "every card lands in the same lane" (lanes are 50/50 in the 332k-play corpus).
    if _decisions["n"] % 2:
        return (LANE_X[1], LANE_X[0])
    return (LANE_X[0], LANE_X[1])


def _legacy_cells(state):
    out = [(4.5, 12.0), (13.5, 12.0), (6.5, 3.0), (11.5, 3.0)]
    for f in sorted(state.get("enemy_units", []), key=lambda u: -u.get("w", 0))[:3]:
        tx, ty = to_sim(f["x"], f["y"])
        out.append((tx, max(1.0, ty - 1.6)))
    mine = [u for u in state.get("all_units", []) if u.get("side") == "ours"]
    if mine:
        u = max(mine, key=lambda u: u["y"])
        tx, ty = to_sim(u["x"], u["y"])
        out.append((tx, max(1.0, ty - 1.2)))
    return out


def candidate_cells(state, team, card_name):
    """Candidate cells in SIM tiles: role depth in both lanes, a back cell, and threat-relative cells."""
    if LEGACY:
        return _legacy_cells(state)
    lanes = _lane_order(state)
    role_y = ROLE_Y.get(card_name, DEFAULT_ROLE_Y)
    out = []
    if card_name in SPELLS:
        foes = state.get("enemy_units") or []
        out.append((lanes[0], 21.0))                      # enemy-side friendly half of the arena
        out.append((lanes[1], 21.0))
        for cx, cy, n in sorted(_cluster(foes, 130), key=lambda g: -g[2])[:2]:
            tx, ty = to_sim(cx, cy)
            out.append((tx, ty))
    else:
        out.append((lanes[0], role_y))                    # the card's role depth, weak lane first
        out.append((lanes[1], role_y))
        out.append((lanes[0], BACK_Y))                    # safe cycle
        out.append((lanes[1], BACK_Y))
        out.append((lanes[0], max(BACK_Y, role_y - 4.0)))
        for cx, cy, n in sorted(_cluster(state.get("enemy_units") or [], 130), key=lambda g: -g[2])[:2]:
            tx, ty = to_sim(cx, cy)
            out.append((min(16.5, max(1.0, tx)), min(15.0, max(3.5, ty - 1.5))))   # on the threat
        mine = [u for u in state.get("all_units", []) if u.get("side") == "ours"]
        if mine:
            u = max(mine, key=lambda u: u["y"])
            tx, ty = to_sim(u["x"], u["y"])
            out.append((min(16.5, max(1.0, tx)), min(15.0, max(3.5, ty - 1.2))))
    return search_core.distinct_cells(out)[:8]


def _cluster(points, radius):
    """Greedy clustering of screen-pixel unit dicts -> [(cx, cy, n)]."""
    pts = list(points)
    groups = []
    while pts:
        seed = pts.pop()
        members = [seed]
        changed = True
        while changed:
            changed = False
            cx = sum(m["x"] for m in members) / len(members)
            cy = sum(m["y"] for m in members) / len(members)
            for p in list(pts):
                if ((p["x"] - cx) ** 2 + (p["y"] - cy) ** 2) ** 0.5 <= radius:
                    members.append(p)
                    pts.remove(p)
                    changed = True
        groups.append((sum(m["x"] for m in members) / len(members),
                       sum(m["y"] for m in members) / len(members), len(members)))
    return groups


def _choose(scored, card_name):
    """Highest score; exact ties go to the cell used least recently / least often this match.

    v6.8.0 kept the first candidate whenever scores tied, and for a cycle deploy they all tie — so every
    deploy landed on (4.5, 12.0). Recency tie-breaking makes that impossible without touching the scores
    themselves: a genuinely better cell still wins outright.
    """
    if not scored:
        return None, None
    best = max(sc for sc, _ in scored)
    tied = [(sc, cell) for sc, cell in scored if abs(sc - best) <= 1e-6]
    last_card = _last["card"]
    last_cell = _last["cell"]

    def rank(item):
        _, cell = item
        key = (round(cell[0], 1), round(cell[1], 1))
        differs = 1 if (card_name != last_card and key == last_cell) else 0
        return (differs, _usage.get(key, 0))

    sc, cell = min(tied, key=rank)
    key = (round(cell[0], 1), round(cell[1], 1))
    _usage[key] = _usage.get(key, 0) + 1
    _last["cell"] = key
    _last["card"] = card_name
    return sc, cell


def refine(state, team, card_name, fallback_target):
    """Best cell for `card_name` as SCREEN pixels, or the rule's target if anything fails."""
    try:
        _decisions["n"] += 1
        hand = sorted(state.get("hand") or [], key=lambda h: h.get("slot", 0))
        mine = []
        for u in state.get("all_units", []):
            if u.get("side") != "ours" or not u.get("name"):
                continue
            tx, ty = to_sim(u["x"], u["y"])
            mine.append(dict(card=u["name"], tx=tx, ty=ty, hp=None))
        foes = []
        for u in state.get("enemy_units", []):
            if not u.get("name"):
                continue
            tx, ty = to_sim(u["x"], u["y"])
            foes.append(dict(card=u["name"], tx=tx, ty=ty, hp=None))

        tower_hp = None
        ours, theirs = state.get("our_towers"), state.get("enemy_towers")
        if ours and theirs:
            def row(bars):
                hp = [4824, 3052, 3052]
                for b in bars:
                    slot = 1 if b["x"] < 400 else 2
                    hp[slot] = max(0, int(3052 * min(1.0, b["w"] / 83.0)))
                return hp
            tower_hp = [row(ours), row(theirs)]

        # The snapshot's hand must be the LIVE hand, slot for slot: live_state.build() orders the deck so
        # shuffle=0 reproduces it. Otherwise the rollout scores a different card than the one being played.
        battle = live_state.build(mine, foes, state.get("elixir") or 0, tower_hp,
                                  hand=[h["name"] for h in hand])
        if battle is None:
            return fallback_target
        names = [h["name"] for h in hand]
        if card_name not in names:
            return fallback_target
        slot = names.index(card_name)
        blob = battle.save()
        score = _legacy_score if LEGACY else _score
        scored = []
        for tx, ty in candidate_cells(state, team, card_name):
            x, y = int(tx * S.TILE), int(ty * S.TILE)
            try:
                if battle.check_deploy(team, slot, x, y) != 0:
                    continue
            except Exception:
                continue
            sc = score(blob, team, slot, x, y)
            if sc is None:
                continue
            scored.append((sc, (tx, ty)))
        if LEGACY:
            # v6.8.0's selection: strictly-greater comparison, so exact ties keep the first candidate.
            cell = None
            best = None
            for sc, c in scored:
                if best is None or sc > best:
                    best, cell = sc, c
        else:
            sc, cell = _choose(scored, card_name)
        if cell is None:
            return fallback_target
        return to_screen(*cell)
    except Exception:
        return fallback_target
