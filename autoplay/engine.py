"""Decision engine: interprets a Strategy against a Senses state."""
import json
import os
import warnings
from typing import Optional

TOWER_X = (215, 610)      # our princess towers: never deploy inside these footprints
SAFE = (250, 900)
_HOLD = {"start": None, "last": 0.0}   # when the win-condition hold began, so it cannot run for 40 s
_DEFER_BANK = {"start": None, "last": -1e9}  # v7.32: bounded latch for a minor-threat push bank


def clear_of_towers(x: int) -> int:
    """Move a deploy off a tower WITHOUT pushing it into the map corner.

    Block 43 logged SUPPORT placing Musketeer, Archers, Minions and Mini P.E.K.K.A at x=695-724 - the far right
    edge - because a unit walking at x=640 is inside 85 px of the 620 tower and the old rule answered "tx + 85",
    i.e. further out. A card dropped at the corner walks the length of the arena before it joins the push, so the
    support arrives alone and dies. When both sides of the tower are legal, take the one nearer the lane centre.
    """
    for tx in TOWER_X:
        if abs(x - tx) < 85:
            out = tx + 85 if x >= tx else tx - 85
            inw = tx - 85 if x >= tx else tx + 85
            if 60 <= out <= 740 and 60 <= inw <= 740:
                return inw if abs(inw - 400) <= abs(out - 400) else out
            return max(60, min(740, out if 60 <= out <= 740 else inw))
    return max(60, min(740, x))


def _pick(hand, name_part, max_cost=None):
    for h in hand:
        if name_part.lower() in h["name"].lower():
            if max_cost is None or h["cost"] <= max_cost:
                return h
    return None


def _cluster_members(points, radius):
    """Like _cluster but keeps the member list, so a spell can aim at a UNIT rather than the centroid
    between units. Jerry: 'why all fireball fired missed the target' - a centroid can sit in the gap
    between two skeletons and hit neither."""
    pts = list(points)
    groups = []
    while pts:
        seed = pts.pop()
        members = [seed]
        changed = True
        while changed:
            changed = False
            for p in list(pts):
                cx = sum(m["x"] for m in members) / len(members)
                cy = sum(m["y"] for m in members) / len(members)
                if ((p["x"] - cx) ** 2 + (p["y"] - cy) ** 2) ** 0.5 <= radius:
                    members.append(p)
                    pts.remove(p)
                    changed = True
        mx = sorted(m["x"] for m in members)[len(members) // 2]
        my = sorted(m["y"] for m in members)[len(members) // 2]
        groups.append((mx, my, len(members), members))
    return groups


def _cluster(points, radius):
    """Greedy clustering; returns list of (centroid, members)."""
    pts = list(points)
    groups = []
    while pts:
        seed = pts.pop()
        members = [seed]
        changed = True
        while changed:
            changed = False
            for p in list(pts):
                cx = sum(m["x"] for m in members) / len(members)
                cy = sum(m["y"] for m in members) / len(members)
                if ((p["x"] - cx) ** 2 + (p["y"] - cy) ** 2) ** 0.5 <= radius:
                    members.append(p)
                    pts.remove(p)
                    changed = True
        groups.append((sum(m["x"] for m in members) / len(members),
                       sum(m["y"] for m in members) / len(members), len(members)))
    return groups


_LANE = {"flip": 0}
# v7.24: remember the last card the CYCLE rule played, so it cannot dump the same one back-to-back.
_LAST = {"name": None, "t": -1e9}
_SPAWN = {"t": -1e9}      # v11.0: when the spawner building was last placed, so "spawn regularly" is a rate
_LOWCONF = {"slot": None, "t": -1e9}


def _is_amb(h, s):
    """Per-slot ambiguity using the strategy's own bar.

    Measured 2026-12-09 on the 16 labelled slots: 8 correct decodes sit below 0.12, two of them at 0.009 and
    -0.008. The flag from senses is therefore advisory; the threshold belongs to the strategy so a looser bar
    can be tested as a real arm instead of a code edit.
    """
    bar = float(getattr(s, "amb_margin", 0.12))
    m = h.get("margin")
    return bool(m is not None and float(m) < bar)


def _hand_gap(playable, s):
    """Decoder gap over the playable slots, in the unit selected by `hand_gap_mode`."""
    if not playable:
        return 0.0
    per_slot = [max(0.0, float(h.get("margin", 0.0) or 0.0)) for h in playable]
    total = sum(per_slot)
    if getattr(s, "hand_gap_mode", "mean") == "sum":
        return total
    return total / len(per_slot)


MEAN_FLOOR_CAP = 0.12


def _hand_gap_floor(s):
    """Threshold in the same unit as the gap. The mean scale is calibrated to the per-slot `amb` threshold
    (0.12), so a hand whose average margin clears that bar is treated as readable."""
    floor = float(getattr(s, "hand_gap_floor", 0.15))
    if getattr(s, "hand_gap_mode", "mean") == "sum":
        return floor
    if floor > MEAN_FLOOR_CAP:
        warnings.warn(f"hand_gap_floor={floor} is above the mean-scale cap {MEAN_FLOOR_CAP}; the gate uses "
                      f"{MEAN_FLOOR_CAP}. Tightening the floor has no effect in 'mean' mode.", RuntimeWarning,
                      stacklevel=2)
        return MEAN_FLOOR_CAP
    return floor


def _low_confidence_cycle(state, s, playable):
    """Defend or cycle by slot readiness when the hand assignment cannot support name-based rules.

    Spells are excluded here for the SAME reason the confident CYCLE excludes them: this path picks by cost and
    slot order, and a misassigned slot carries a wrong cost, so the cheapest-looking card can be the Fireball.
    Measured on the 30-match block: 49 Fireball deploys, 40 of them "LOW-CONF CYCLE" - about 1.3 wasted spells a
    match, 5+ elixir a match thrown at nothing. A spell is only correct on the cluster/tower-finish rules.
    """
    if not playable:
        return None
    _spells = ("Arrows", "Fireball", "Rocket", "Zap", "Lightning", "Poison", "Freeze", "Mirror", "Tornado",
               "Earthquake", "Snowball", "Giant Snowball", "Barbarian Barrel", "The Log", "Royal Delivery",
               "Rage", "Clone", "Graveyard", "Party Rocket", "Heal Spirit", "Skeleton Barrel")
    playable = [h for h in playable if h.get("name") not in _spells]
    if not playable:
        return None
    t = float(state.get("elapsed") or 0.0)
    gap = float(getattr(s, "cycle_min_gap", 0.0) or 0.0)
    if gap and t - _LOWCONF["t"] < gap:
        return None
    blocked_slots = set(state.get("low_conf_blocked_slots") or ())
    awaitable = [h for h in playable if h.get("slot") not in blocked_slots]
    if awaitable:
        playable = awaitable
    pool = [h for h in playable if h.get("slot") != _LOWCONF["slot"]] or playable
    card = dict(min(pool, key=lambda h: (float(h.get("cost", 99)), int(h.get("slot", 99)))))
    card["low_conf"] = True
    threats = state.get("threats") or []
    if threats:
        threat = max(threats, key=lambda u: float(u.get("y", 0)))
        y = float(threat.get("y", 800)) + float(getattr(s, "defend_intercept_dy", 40) or 40)
        y = max(float(getattr(s, "defend_y_min", 700)),
                min(float(getattr(s, "defend_y_max", 1060)), y))
        target = (max(40, min(760, int(threat.get("x", 400)))), int(y))
        reason = f"DEFEND LOW-CONF slot {card.get('slot')} at {state.get('elixir')} elixir"
    else:
        lanes = getattr(s, "cycle_lanes", (330, 470))
        lane = _LANE["flip"]
        _LANE["flip"] ^= 1
        target = (lanes[lane], getattr(s, "cycle_y", 900))
        reason = f"LOW-CONF CYCLE slot {card.get('slot')} at {state.get('elixir')} elixir"
    _LOWCONF["slot"] = card.get("slot")
    _LOWCONF["t"] = t
    return {
        "card": card,
        "target": target,
        "reason": reason,
    }


def _push_target(state, s):
    """Resolve the configured PUSH placement, including weaker-tower lane targeting."""
    gy = getattr(s, "giant_target_y", None)
    target = (s.giant_target[0], gy) if gy else s.giant_target
    if getattr(s, "lane_targeting", False):
        tw = state.get("enemy_towers") or []
        left = [b for b in tw if b["x"] < 400]
        right = [b for b in tw if b["x"] >= 400]
        lw = left[0]["w"] if left else 0
        rw = right[0]["w"] if right else 0
        if lw and rw and lw != rw:
            gy = getattr(s, "giant_target_y", 754)
            target = (330, gy) if lw < rw else (470, gy)
    return target


def _decide(state, s) -> Optional[dict]:
    """Return {card, target, reason} or None."""
    e = state["elixir"]
    hand = state["hand"]
    if e is None or not hand:
        return None
    # Card availability. Two things make a card unplayable regardless of elixir: the slot is mid-refill (empty
    # while the next card slides in) and the card is greyed because the player cannot afford it. Both refuse the
    # tap silently, so they are filtered here instead of being discovered by a failed deploy.
    playable = [h for h in hand if h.get("ready", True) and h["cost"] <= e]
    if not playable:
        return None
    available_hand = playable
    if getattr(s, "low_confidence_cycle", False):
        # Two formulas share one threshold, and only one of them measures identity.
        #   "sum"  (pre-2026-12-08): total sum of the four per-slot margins. Measured on 12 frames it separates
        #          perfectly by AFFORDABILITY (4 playable -> 0.29-0.75, 1 playable -> 0.02-0.12), so it fires
        #          when the bot is poor, not when it cannot read the hand. Reported "low-confidence %" was
        #          therefore partly an elixir statistic.
        #   "mean" (default): sum divided by the number of playable slots, so the same per-slot margins give the
        #          same decision regardless of how many cards are affordable.
        gap = _hand_gap(playable, s)
        all_ambiguous = all(_is_amb(h, s) for h in playable)
        floor = _hand_gap_floor(s)
        if all_ambiguous or gap < floor:
            return _low_confidence_cycle(state, s, playable)
    # Prefer cards from a hand the decoder actually committed to. `amb` means the best and second-best injective
    # assignments were within 0.15 of each other, i.e. the identity is a coin flip; the card is still playable,
    # it just should not be the first choice when a confident alternative exists.
    sure = [h for h in playable if not _is_amb(h, s)]
    if sure:
        playable = sure
    hand = playable

    threats = sorted(state["threats"], key=lambda b: -b["y"])
    enemy_units = state["enemy_units"]
    our_units = [u for u in state["all_units"] if u["side"] == "ours"]
    # One list for every spell in the game, not the two this deck happens to run: CYCLE must never pick any of
    # them, and a future deck with Rocket or Poison must inherit that protection for free.
    SPELLS = ("Arrows", "Fireball", "Rocket", "Zap", "Lightning", "Poison", "Freeze", "Mirror", "Tornado",
              "Earthquake", "Snowball", "Giant Snowball", "Barbarian Barrel", "The Log", "Royal Delivery")
    troops = [h for h in hand if h["name"] not in SPELLS]
    # No `or hand` fallback: when the hand is all spells, `troops` is empty and that emptiness is the signal to
    # hold. The fallback used to put the spells straight back in and let CYCLE spend a 4-elixir Fireball as a dump.
    # `troops or hand` keeps this value defined when the hand is all spells; it only feeds the cycle THRESHOLD,
    # never the choice of card. The CYCLE branch below returns before consuming it in that case.
    cheapest = min(troops or hand, key=lambda h: h["cost"])

    # Defensive posture: how hurt are we? (sum of the princess-tower bars, each ~83 px at full)
    _ours = state.get("our_towers") or []
    _our_hp = sum(b.get("w", 0) for b in _ours) if _ours else None
    _full = getattr(s, "tower_bar_full", 83) * 2
    # Opt-in per strategy. This shipped as an unconditional engine rule, which silently contaminated the v7.9
    # baseline it was supposed to be tested against: v7.9's two recorded losses logged SUPPORT=0 because the
    # posture suppressed its attack modes whenever a tower was hurt. Measured lesson: an experiment belongs behind
    # a flag, or it rewrites the thing it is measured against.
    _hurt = bool(getattr(s, "defensive_posture", False)
                 and _our_hp is not None and _our_hp < 0.75 * _full)
    state["_hurt"] = _hurt

    # --- 1. spells on a cluster (v6.3 can disable both spell and defence rules) (only worth it on >= N targets) -----------------
    if enemy_units and getattr(s, "spells_enabled", True):
        # Read his archetype off the opponent model and adapt the spell. A swarm deck is exactly where
        # Jerry's advice applies ("use fireball to hit the dense troop"): his replay showed 15 units inside
        # 120 px, which no single high-damage card can answer, and Fireball at 4 elixir trades for far more
        # than a troop card can. Against beatdown the reverse holds, so the bar goes UP and elixir is saved.
        _arch = (state.get("opp") or {}).get("archetype")
        _px = int(s.cluster_px * (1.35 if _arch == "swarm" else 1.0))
        _fb_min = max(2, s.fireball_min_targets - (1 if _arch == "swarm" else 0))
        _ar_min = max(2, s.arrows_min_targets - (1 if _arch == "swarm" else 0))
        if _arch == "beatdown":
            _fb_min += 1
            _ar_min += 1
        for cx, cy, n, _mem in sorted(_cluster_members(enemy_units, _px), key=lambda g: -g[2]):
            # Lead the target: enemy troops walk toward our tower (increasing y), so aim a little past the
            # median unit's position - the spell takes ~0.5 s to land. Median of the MEMBERS, not the
            # centroid, so the point sits on a body instead of in the gap between two.
            _lead = int(getattr(s, "spell_lead_px", 25))
            cx = int(cx)
            cy = int(min(1230, cy + _lead))
            if cy < 480 and not getattr(s, "spell_allow_enemy_side", False):
                continue            # their side: not worth a spell, save the elixir
            # v6: the 5,000-battle corpus says forward spells win more than defensive ones
            # (Fireball 53.7-56.0% on their side vs 42.7% on our back), so v6 casts forward.
            # Dense cluster -> Fireball first (it does not matter that Arrows is cheaper when the point is
            # to delete the max damage per elixir); thin cluster -> Arrows, which is the better trade.
            if n >= 4:
                fb = _pick(hand, "Fireball", e)
                if fb and e >= s.fireball_min_elixir:
                    return {"card": fb, "target": (int(cx), int(cy)),
                            "reason": f"SPELL Fireball on {n} dense units ({_arch})"}
            if n >= _ar_min:
                arrows = _pick(hand, "Arrows", e)
                if arrows:
                    return {"card": arrows, "target": (int(cx), int(cy)),
                            "reason": f"SPELL Arrows on {n} clustered units ({_arch})"}
            if n >= _fb_min and e >= s.fireball_min_elixir:
                fb = _pick(hand, "Fireball", e)
                if fb:
                    return {"card": fb, "target": (int(cx), int(cy)),
                            "reason": f"SPELL Fireball on {n} clustered units ({_arch})"}

    # --- 1b. RUSH: he is out of elixir, so spend everything now -----------------
    # Sits BEFORE defence: with the threat threshold at 600 there is almost always some enemy unit in our half,
    # so a "no threats at all" gate made this branch dead code (RUSH fired 0 times in two blocks). A MINOR threat
    # (total bar width < minor_threat_width) does not stop a rush - if he is empty, that small unit is all he has.
    # Jerry: "if we have elixir and he is out, spend all to rush - he cannot defend". The elixir read is an
    # upper bound (see OpponentModel.elixir_now), so this only fires when even the optimistic number is low.
    _opp = state.get("opp") or {}
    _his_max = _opp.get("elixir_max")
    if (os.environ.get("CRA_RUSH_DEBUG") == "1" and _his_max is not None
            and _his_max <= getattr(s, "rush_when_their_elixir_below", 3.0) and e >= getattr(s, "rush_min_elixir", 6.0)):
        _d = sum(u.get("w", 0) for u in threats)
        print(f"    [rush-dbg] e={e:.1f} his<={_his_max} threats={len(threats)} danger={_d} "
              f"rush_enabled={getattr(s, 'rush_enabled', None)}")
    if (_his_max is not None and _opp.get("has_spend") and getattr(s, "rush_enabled", False)
            and _his_max <= getattr(s, "rush_when_their_elixir_below", 3.0)
            and e >= getattr(s, "rush_min_elixir", 6.0)
            and sum(u.get("w", 0) for u in threats) < getattr(s, "rush_max_threat_width", 120)):
        _towers = [b for b in (state.get("enemy_towers") or []) if b.get("w")]
        _lane_x = 260
        if _towers:
            _weak = min(_towers, key=lambda b: b["w"])
            _lane_x = int(_weak["x"])
        # the win condition first if it is affordable, else the strongest damage card we hold
        _rush = (_pick(hand, "Giant", e) or _pick(hand, "Mini", e) or _pick(hand, "Musketeer", e)
                 or _pick(hand, "Knight", e) or cheapest)
        if _rush and _rush["cost"] <= e:
            # A rush is quick pressure: place at the BRIDGE, not at our own back. It was using giant_target_y
            # (950, our half), so the "rush" walked the whole field before arriving - measured in a block-14
            # match: 'RUSH Musketeer @(409,950)'.
            return {"card": _rush, "target": (clear_of_towers(_lane_x), int(getattr(s, "rush_target_y", 700))),
                    "reason": f"RUSH {_rush['name']} - his elixir <= {_his_max} (bound)"}

    # --- 1c. ATTACK FLOOR: stop defending forever ---------------------------------
    # Measured over blocks 5-12: 62-109 DEFEND decisions per block against 0-4 PUSHES, and 13W-29L (31%). The
    # threats-visible-at-600 fix made "our half is clear" almost never true, so the win condition was never spent
    # and every loss scored zero crowns. If the elixir bar is nearly full while we are only defending, that is
    # elixir turning into nothing: push anyway, as long as the incoming force is not a full second push.
    _danger_all = sum(u.get("w", 0) for u in threats)
    if (getattr(s, "attack_floor_enabled", False)
            and e >= getattr(s, "attack_floor_elixir", 9.0)
            and float(state.get("elapsed") or 0.0) >= getattr(s, "attack_floor_min_elapsed", 0.0)
            and _danger_all < getattr(s, "attack_floor_max_danger", 150)):
        _af = (_pick(hand, "Giant", e) or _pick(hand, "Mini", e) or _pick(hand, "Musketeer", e))
        if _af:
            _tx = int(getattr(s, "giant_target", (400, 950))[0])
            return {"card": _af, "target": (clear_of_towers(_tx), int(getattr(s, "giant_target_y", 560))),
                    "reason": f"ATTACK-FLOOR {_af['name']} at {e:.1f} elixir (danger {_danger_all})"}

    # --- 2. defence ------------------------------------------------------------
    # ...unless we already have troops across the river and the threat is MINOR. Jerry's observation:
    # "why you not support your troop in combo?" - defence was unconditional, so a live push on their
    # side was abandoned the moment any single enemy unit appeared in our half. A push that is already
    # hitting a tower is worth more than answering one damaged unit.
    _across_now = [u for u in (state.get("all_units") or [])
                   if u.get("side") == "ours" and u["y"] < getattr(s, "river_y", 520)]
    _danger = sum(u.get("w", 0) for u in threats)
    if (_across_now and threats
            and getattr(s, "combo_over_minor_defence", True)
            and _danger < getattr(s, "minor_threat_width", 45)
            and e >= getattr(s, "combo_min_elixir", 3.0)):
        _sup = (_pick(hand, "Musketeer", e) or _pick(hand, "Archers", e)
                or _pick(hand, "Minions", e) or _pick(hand, "Mini", e))
        if _sup:
            _fx = int(sum(u["x"] for u in _across_now) / len(_across_now))
            _fy = int(sum(u["y"] for u in _across_now) / len(_across_now))
            return {"card": _sup,
                    "target": (clear_of_towers(_fx), max(getattr(s, "river_y", 520) - 40, min(700, _fy + 90))),
                    "reason": f"COMBO {_sup['name']} over minor threat (danger {_danger})"}

    # v7.30: test whether DEFEND-first priority is what prevents a win-condition push. This opt-in
    # branch is intentionally narrow: one minor threat may be ignored only while Giant is already
    # affordable and in hand. It returns None while banking, and reuses the ordinary supported
    # push gate once ready. Major threats, multiple detections, and missing Giant still defend.
    # v7.32 adds a bounded latch so a transient minor threat cannot turn the bank into CYCLE.
    if getattr(s, "defer_defence_for_push", False):
        _defer_t = float(state.get("elapsed") or 0.0)
        _defer_budget = float(getattr(s, "defer_hold_budget", 0.0) or 0.0)
        if _defer_t < _DEFER_BANK["last"] - 5.0:
            _DEFER_BANK["start"] = None
        _DEFER_BANK["last"] = _defer_t
        _defer_gate = (
            threats if getattr(s, "push_clears", "field") == "our_half"
            else state.get("enemy_units") or []
        )
        _defer_wc = str(getattr(s, "wincon_card", "Giant") or "Giant")
        _defer_hand = (
            available_hand if getattr(s, "defer_accepts_ambiguous_wincon", False) else hand
        )
        _defer_giant = _pick(_defer_hand, _defer_wc, e)
        _defer_m = state.get("elixir_mult", 1.0) or 1.0
        _defer_min = max(6.0, float(getattr(s, "giant_min_elixir", 9.0)) - (_defer_m - 1.0))
        _defer_sup = [c for c in (
            _pick(hand, "Musketeer", e), _pick(hand, "Archers", e),
            _pick(hand, "Mini", e), _pick(hand, "Minions", e),
        ) if c]
        _defer_sup_cost = min((c.get("cost") or 99) for c in _defer_sup) if _defer_sup else 0
        _defer_ready = (
            (not getattr(s, "push_needs_support_elixir", False))
            or (not _defer_sup)
            or e >= 5.0 + _defer_sup_cost - 0.5
        )
        _defer_safe = (
            _danger < getattr(s, "minor_threat_width", 45)
            and len(_defer_gate) <= getattr(s, "giant_max_enemy_units", 0)
            and not _hurt
            and not getattr(s, "giant_only_when_ahead", False)
            and getattr(s, "push_enabled", True)
        )
        if _DEFER_BANK["start"] is not None:
            if (not _defer_safe or not _defer_giant
                    or _defer_budget <= 0
                    or (_defer_t - _DEFER_BANK["start"]) >= _defer_budget):
                _DEFER_BANK["start"] = None
            elif e >= _defer_min and _defer_ready:
                _DEFER_BANK["start"] = None
                return {"card": _defer_giant, "target": _push_target(state, s),
                        "reason": (f"PUSH {_defer_wc} after deferring minor defence "
                                   f"(elixir {e}, their units {len(_defer_gate)})")}
            else:
                return None
        if threats and _defer_safe and _defer_giant:
            if e >= _defer_min and _defer_ready:
                return {"card": _defer_giant, "target": _push_target(state, s),
                        "reason": (f"PUSH {_defer_wc} after deferring minor defence "
                                   f"(elixir {e}, their units {len(_defer_gate)})")}
            if _defer_budget > 0:
                _DEFER_BANK["start"] = _defer_t
            return None

    # Campaign (gold): a stray unit still walking up the lane is not yet a tower threat - keep cycling instead.
    # With the gate off (ladder default) nothing about this block changes.
    _skip_defence = False
    if getattr(s, "defend_only_when_tower_threatened", False) and threats:
        _near = [u for u in threats if float(u.get("y", 0)) >= float(getattr(s, "defend_threat_y", 760))]
        if _near:
            threats = _near
        else:
            _skip_defence = True
    if threats and not _skip_defence and getattr(s, "defence_enabled", True):
        # Pick the DANGEROUS lane, not the first unit in the list. With seven units massing on one
        # side and one poke on the other, threats[0] could be the single poke, so the bot answered
        # the wrong lane while the real push walked in - observed in a recorded match (8 enemy units,
        # 7 of them right of centre). Danger = total HP-bar width per lane.
        _lanes = {}
        for u in threats:
            _k = 0 if u["x"] < 400 else 1
            _lanes.setdefault(_k, []).append(u)
        if getattr(s, "defend_lane_mode", "width") == "nearest":
            # v7.33: answer the lane whose closest threat is nearest our tower, not the widest lane.
            _lane_key = max(_lanes, key=lambda k: max(u.get("y", 0) for u in _lanes[k]))
        else:
            _lane_key = max(_lanes, key=lambda k: sum(u.get("w", 0) for u in _lanes[k]))
        _lane = sorted(_lanes[_lane_key], key=lambda u: -u["y"])       # nearest our tower first
        t = _lane[0]
        state["_defend_lane"] = _lane_key
        tanky = t["w"] >= s.tank_bar_width
        candidates = []
        if getattr(s, "air_aware", False) and t.get("air") is True:
            # air threat: ground-only defenders are wasted
            air_c = [_pick(hand, "Minions", e), _pick(hand, "Firecracker", e)]
            pick = next((c for c in air_c if c), None)
            if pick:
                tx = clear_of_towers(int(t["x"]))
                _lo = max(getattr(s, "defend_y_min", 800),
                          int(t["y"]) + int(getattr(s, "defend_front_offset", 20)))
                _hi = getattr(s, "defend_y_max", 1060)
                ty = max(_lo, min(_hi, int(t["y"]) + s.defend_intercept_dy))
                return {"card": pick, "target": (tx, ty),
                        "reason": f"DEFEND-AIR x={t['x']} -> anti-air {pick['name']}"}
        # GROUND-ONLY melee (Mini P.E.K.K.A, Prince, Knight, Valkyrie, Giant, Hog, Barbarians) cannot hit air.
        # Jerry's replay: a single Mini P.E.K.K.A walked in and sat in our half on 182 of 200 frames chipping the
        # tower. Minions are immune to it and out-damage it, so against that class the air card is the answer -
        # not a ground card that trades evenly and dies.
        _nm = (t.get("name") or "").lower().replace(" ", "_")
        _GROUND_ONLY = ("minipekka", "mini_p.e.k.k.a", "prince", "knight", "valkyrie", "giant", "hog_rider",
                        "barbarian", "pekka", "skeleton", "goblin", "brawler", "bomber")
        if _nm in _GROUND_ONLY:
            _air = _pick(hand, "Minions", e)
            if _air:
                _tx = clear_of_towers(int(t["x"]))
                _lo = max(getattr(s, "defend_y_min", 800),
                          int(t["y"]) + int(getattr(s, "defend_front_offset", 20)))
                _hi = getattr(s, "defend_y_max", 1060)
                _ty = max(_lo, min(_hi, int(t["y"]) + getattr(s, "defend_intercept_dy", 0)))
                return {"card": _air, "target": (_tx, _ty),
                        "reason": f"DEFEND-AIR-COUNTER x={t['x']} -> Minions vs ground-only {_nm}"}
        if tanky:
            candidates += [_pick(hand, "Mini", e), _pick(hand, "Valkyrie", e)]
        candidates += [_pick(hand, "Knight", e), _pick(hand, "Firecracker", e),
                       _pick(hand, "Minions", e)]
        if e > s.elixir_reserve:
            candidates.append(cheapest)
        # Never answer a push with the win condition or a spell. A Giant spent defending is the
        # win condition thrown away: measured 24 of 661 DEFEND decisions (3.6%) used the Giant and
        # 32 (4.8%) used a spell, on a deck whose whole plan is Giant + support.
        # Random-deck campaign: the candidates above are LADDER card names (Mini, Valkyrie, Knight, Firecracker,
        # Minions). A dealt deck usually contains none of them, so `candidates` is EMPTY and the pick falls through
        # to whatever a later fallback grabs. Measured in run 22's trace: DEFEND -> Rage (2) five times and
        # DEFEND -> Miner (3) six times against single pushes. These role sets let the same branch answer with a
        # card that can actually fight instead of a spell.
        _SPELLS = ("Arrows", "Fireball", "Rocket", "Zap", "Lightning", "Poison", "Rage", "Clone", "Freeze",
                   "Earthquake", "Giant Snowball", "The Log", "Barbarian Barrel", "Tornado", "Graveyard", "Mirror",
                   "Royal Delivery", "Party Rocket", "Heal Spirit", "Skeleton Barrel")
        _maxc = getattr(s, "defence_max_cost", 4)
        candidates = [c for c in candidates
                      if c and c.get("name") not in _SPELLS and c.get("cost", 99) <= _maxc]
        if not any(candidates):
            # Campaign fallback: a defensive building first (it holds a lane and pulls), else the cheapest troop
            # that is not a spell. Spells stay out of a single-target defence entirely.
            # Only a DEFENSIVE building is a defender. Run 25 defended with Mortar @(300,724) and a spawner hut is
            # just as bad: their value is attacking a tower, not killing a push. Order: defensive building, then a
            # troop, then any other building, then cheapest.
            _DEF_BUILDINGS = ("Cannon", "Tesla", "Inferno Tower", "Bomb Tower", "Furnace")
            _OTHER_BUILDINGS = ("X-Bow", "Mortar", "Goblin Hut", "Barbarian Hut", "Party Hut", "Tombstone",
                                "Elixir Collector", "Goblin Cage")
            _pool = [c for c in hand if c and c.get("cost", 99) <= e and c.get("name") not in _SPELLS]
            _pool.sort(key=lambda c: (0 if c.get("name") in _DEF_BUILDINGS else
                                      2 if c.get("name") in _OTHER_BUILDINGS else 1, c.get("cost", 99)))
            candidates = _pool[:1]
        # layered defence: a high-HP threat gets two answers, not one
        if getattr(s, "layered_defence", False) and t["w"] >= 40 and e >= s.layer_min_elixir:
            pick = next((c for c in [_pick(hand, "Mini", e), _pick(hand, "Valkyrie", e)] if c), None)
        else:
            pick = next((c for c in candidates if c and c["cost"] <= e), None)
        if pick:
            tx = clear_of_towers(int(t["x"]))
            # The defender must land BETWEEN the threat and our tower, never behind it. With the old window
            # (700..800) a threat already at y=880 got a defender at y=800 - i.e. spawned behind it - so the unit
            # walked on and chipped the tower untouched. That is the single-unit leak Jerry reported.
            # v9.12: defend_front_offset lets a strategy put the defender IN FRONT of the threat (negative) so it
            # intercepts early, instead of behind it (positive, the old fixed +20) where it only arrives after the
            # push has already reached the tower.
            lo = max(getattr(s, "defend_y_min", 800),
                     int(t["y"]) + int(getattr(s, "defend_front_offset", 20)))
            hi = getattr(s, "defend_y_max", 1060)
            ty = max(lo, min(hi, int(t["y"]) + s.defend_intercept_dy))
            return {"card": pick, "target": (tx, ty),
                    "reason": f"DEFEND {len(threats)} threat(s) x={t['x']} w={t['w']}"
                              f"{' tank' if tanky else ''}"}

    # --- 2b. SPAWNER PRESSURE (v11.0): a building on a clock ------------------------------------------
    # A spawner deck wins by never being idle: the hut keeps producing troops, which forces the opponent to answer
    # in one lane while the win condition pressures the other. Nothing in this codebase ever placed a building on a
    # schedule - CYCLE would dump the hut as a cheap card at the back wall if it happened to be cheapest.
    # The rule fires at most once per spawner_interval seconds, only when no threat needs answering (defence is
    # resolved above), and only if the hut is affordable with the reserve left intact.
    _sp_card = str(getattr(s, "spawner_card", "") or "")
    if _sp_card and not _hurt:
        _sp = _pick(hand, _sp_card, e)
        _sp_gap = float(getattr(s, "spawner_interval", 0.0) or 0.0)
        _t_now = float(state.get("elapsed") or 0.0)
        if _sp and _sp_gap and (_t_now - _SPAWN["t"]) >= _sp_gap:
            if _t_now < _SPAWN["t"] - 5.0:          # a new match restarts the clock
                _SPAWN["t"] = -1e9
            _SPAWN["t"] = _t_now
            _tx, _ty = getattr(s, "spawner_target", (330, 760))
            return {"card": _sp, "target": (clear_of_towers(int(_tx)), int(_ty)),
                    "reason": f"SPAWN {_sp_card} on the {_sp_gap:.0f}s clock (elixir {e})"}

    # --- 3. SUPPORT / COUNTERPUSH: put damage behind whatever is already walking ---
    # This is the behaviour the deck is built for and the bot has never done: in 271 logged deploys, 1 landed
    # within 3 s of another, so every tank and every defender walked alone. Beatdown guides are unanimous that
    # the tank alone is the mistake - the tank absorbs, the support does the damage.
    # v9.5 experiment: SUPPORT fires ~1.7x as often as DEFEND (105 vs 63 in the 10-match hand-fix block) and
    # places troops behind our own line at y=700, where they neither defend nor pressure. `counterpush` is the
    # only switch for this rule, so an experiment arm turns it off rather than inventing a second flag.
    if getattr(s, "counterpush", False) and not _hurt:
        river = getattr(s, "river_y", 520)
        # Units already ACROSS the river are worth more than units walking towards it: the push is live, the
        # tower is taking damage, and one more body converts it. Previously the support target was clamped to
        # y >= 700 (our own half), so a card sent to help a unit at y=430 landed 270 px behind it and arrived
        # alone - which is why "support" never turned into a grouped push.
        across = [u for u in our_units if u["y"] < river]
        lead = across or [u for u in our_units if u["y"] < s.counterpush_unit_y]
        min_e = getattr(s, "combo_min_elixir", 3.0) if across else s.counterpush_min_elixir
        if lead and e >= min_e:
            # ranged-first support: Musketeer and Archers out-range the tower, Minions fly over ground troops
            support = (_pick(hand, "Musketeer", e) or _pick(hand, "Archers", e)
                       or _pick(hand, "Minions", e) or _pick(hand, "Mini", e))
            if support:
                fx = int(sum(u["x"] for u in lead) / len(lead))
                fy = int(sum(u["y"] for u in lead) / len(lead))
                x = clear_of_towers(fx)
                pad = getattr(s, "support_gap", 90)
                if across:
                    # land just behind the river-crossing troops so it walks straight into the fight
                    y = max(river - 40, min(getattr(s, "support_join_y", 700), fy + pad))
                    return {"card": support, "target": (x, y),
                            "reason": f"COMBO {support['name']} joins {len(across)} unit(s) across the river at y={y}"}
                # v9.10: a fixed y=700 placed the support 80-180 px behind the lead, so the tank died
                # alone before the card arrived. The 2026-12-10 block fired SUPPORT 333 times and every
                # single target was y=700 - a constant, not a decision. Land it behind THE unit instead,
                # never further back than support_join_y.
                y = min(getattr(s, "support_join_y", 700), fy + pad)
                if y <= fy:
                    y = fy + 40
                return {"card": support, "target": (x, y),
                        "reason": f"SUPPORT {support['name']} behind {len(lead)} advancing unit(s) at y={y}"}

    # --- 3b. finish a wounded tower with a spell ---------------------------------
    # FINISH the tower - and COUNT what it needs. Jerry: "the tower is almost out, hit it directly, and count how
    # many fireballs are needed". Bar width is proportional to remaining HP, so spells needed = ceil(hp / dmg).
    # Urgent mode also engages late (time short) even while the bar is still wide-ish, because a tower that takes
    # one more spell is worth more than a cluster that dies to a Knight anyway.
    if getattr(s, "spell_finish_below", 0) or getattr(s, "spell_finish_urgent", False):
        _tw = [b for b in (state.get("enemy_towers") or []) if b.get("w")]
        _el = float(state.get("elapsed") or 0.0)
        _urgent = (_el >= getattr(s, "spell_finish_after", 150.0)
                   and any(b["w"] <= getattr(s, "spell_finish_below_urgent", 40) for b in _tw))
        wounded = [b for b in _tw if b["w"] <= s.spell_finish_below or _urgent and
                   b["w"] <= getattr(s, "spell_finish_below_urgent", 40)]
        if wounded and e >= s.spell_finish_min_elixir:
            target = sorted(wounded, key=lambda b: b["w"])[0]
            for name in ("Fireball", "Arrows"):
                c = _pick(hand, name, e)
                if c:
                    # how many of THIS spell the tower still needs (bar width ~ remaining HP)
                    _frac = min(1.0, target["w"] / float(getattr(s, "tower_bar_full", 83)))
                    _dmg = (getattr(s, "fireball_damage", 300) if name == "Fireball"
                            else getattr(s, "arrows_damage", 120))
                    _need = max(1, int(-(-(_frac * getattr(s, "tower_hp_max", 2400)) // _dmg)))
                    return {"card": c, "target": (int(target["x"]), int(target.get("y", 210))),
                            "reason": (f"FINISH {name} on tower w={target['w']} "
                                       f"needs~{_need} {name}{' URGENT' if _urgent else ''}")}

    # --- 4. Giant push (lane chosen from the enemy towers' HP bars) ------------
    _wc = str(getattr(s, "wincon_card", "Giant") or "Giant")
    giant = _pick(hand, _wc, e)
    ahead = False
    if getattr(s, "giant_only_when_ahead", False):
        towers = [b for b in (state.get("enemy_towers") or []) if b.get("w")]
        if towers:
            weakest = min(b["w"] for b in towers)
            ahead = weakest <= s.tower_bar_full - s.ahead_tower_bar_delta
        # no tower bars visible = no evidence we are ahead = do not push
    # Double/triple elixir: the same push costs a smaller share of the bar, so the requirement drops. Holding
    # for 9 elixir at 2x is the "waste power" behaviour - the bar caps while the Giant waits.
    _m2 = state.get("elixir_mult", 1.0) or 1.0
    _giant_min = max(6.0, float(getattr(s, "giant_min_elixir", 9.0)) - (_m2 - 1.0))
    # A push with a damaged tower is how both v7.9 losses became 3-crown losses: build first, attack second.
    push_ok = ((not getattr(s, "giant_only_when_ahead", False)) or ahead) and not _hurt
    gate_units = (threats if getattr(s, "push_clears", "field") == "our_half" else enemy_units)
    # CONVERSION GATE (v7.22). Measured over 29 v7.21 games: 12 of 17 losses scored ZERO crowns, while deploys
    # per game were identical in wins and losses (median 40.5 vs 37.0) - so the losses are not over-committing,
    # they are failures to convert. The log shows why: "PUSH Giant (elixir 7.58, their units 0)" in 3x overtime,
    # where the threshold drops to 7.0 - the Giant walks in with 2.5 elixir behind it, no support arrives, and it
    # dies alone. A push now needs the Giant's cost PLUS ~2.5 elixir for the card that follows it, unless nothing
    # left in hand could support it anyway.
    _sup_hand = [c for c in ( _pick(hand, "Musketeer", e), _pick(hand, "Archers", e),
                              _pick(hand, "Mini", e), _pick(hand, "Minions", e)) if c]
    _sup_cost = min((c.get("cost") or 99) for c in _sup_hand) if _sup_hand else 0
    _support_ready = ((not getattr(s, "push_needs_support_elixir", False)) or (not _sup_hand)
                      or e >= 5.0 + _sup_cost - 0.5)      # Giant + the cheapest card that can follow it
    if (getattr(s, "push_enabled", True) and giant and push_ok and e >= _giant_min and _support_ready
            and len(gate_units) <= s.giant_max_enemy_units):
        # Apply the corpus depth unconditionally. It used to sit inside the lane_targeting branch, which only
        # runs when both enemy towers are visible AND unequal, so in practice every push used the dataclass
        # default (400, 940) - our own back wall, three tiles behind the princess tower.
        target = _push_target(state, s)
        return {"card": giant, "target": target,
                "reason": f"PUSH {_wc} (elixir {e}, their units {len(gate_units)})"}

    # --- 4b. surplus pressure: a full bar with nothing to answer is spent at the bridge ---
    bpa = getattr(s, "bridge_push_at", 0.0)
    if bpa and e >= bpa and not threats:
        troop = next((c for c in (giant, _pick(hand, "Mini", e), _pick(hand, "Valkyrie", e),
                                  _pick(hand, "Knight", e), _pick(hand, "Firecracker", e),
                                  _pick(hand, "Minions", e)) if c), None)
        if troop:
            lanes = getattr(s, "bridge_x", (330, 470))
            tw = [b for b in (state.get("enemy_towers") or []) if b.get("w")]
            lane = 0
            if len(tw) >= 2:
                lane = 0 if min(tw, key=lambda b: b["w"])["x"] < 400 else 1
            return {"card": troop, "target": (lanes[lane], getattr(s, "bridge_y", 690)),
                    "reason": f"PRESSURE {troop['name']} at bridge lane {lane} (elixir {e}, no threats)"}

    # --- 5. never leak ---------------------------------------------------------
    # Elixir arrives 1x/2x/3x as the match clock runs; the cycle threshold is a share of the bar, so scale it
    # with the rate or the bot keeps hoarding while the opponent doubles up.
    _m = state.get("elixir_mult", 1.0) or 1.0
    # A doubled bar must not halve the threshold below the card we are about to play: cycle_at 3.0 / 2 = 1.5
    # meant the bot "cycled" at 1.5 elixir with a 3-cost Minions in hand, which is how block 40 logged 45 deploys
    # and elixir spent 192% of what it generated. The floor is the card cost plus a small buffer.
    _thresh = max(s.cycle_at / _m, float(cheapest["cost"]) + 0.5)
    # Opening: inside the first opening_seconds the bot deploys as soon as the cheapest card is affordable.
    # Waiting for a near-full bar at 0-20 s is what produced the 7-deploy, 0-damage losses: the opponent's
    # first push lands while we are still holding elixir, and the match is decided before the cycle starts.
    _elapsed = state.get("elapsed") or 0.0
    _open_s = getattr(s, "opening_seconds", 0.0) or 0.0
    _opening = bool(_open_s and _elapsed < _open_s)
    if _opening:
        _thresh = min(_thresh, float(cheapest["cost"]))
    # v9.11 DEFENCE RESERVE: cycling down to the card cost leaves nothing to answer the counter-push. The block
    # measured 112-125% of generated elixir spent, i.e. the bot is always at zero when a threat appears. Raise the
    # cycle floor to a reserve so one defence is always affordable. Risk (documented): banking has produced 40 s
    # idles before, so this ships as its own arm with deploy-rate monitoring.
    _reserve = float(getattr(s, "cycle_min_elixir", 0.0) or 0.0)
    if _reserve:
        _thresh = max(_thresh, _reserve)
    if e >= _thresh:
        # Hold for the win condition. Measured: cycle_at 8.0 is BELOW giant_min_elixir 9.0, so the bot dumped a
        # cheap card at 8 and never reached 9 - the Giant was in hand all match and PUSH Giant fired 0 times in
        # back-to-back matches, while the deck dealt 0 tower damage. Cycling is only correct when the elixir
        # cannot be spent on the card the strategy is actually built around.
        # win_condition is a MODE ("giant" = push to win, "cycle" = chip), not a card name; map it to the card
        # that elixir should be saved for. Before this, hold-for-wincon compared "giant" against hand names
        # like "Giant" and therefore never fired at all.
        _wc_mode = str(getattr(s, "win_condition", "")).lower()
        _wc = "Giant" if _wc_mode == "giant" else str(getattr(s, "hold_card", "") or "")
        if getattr(s, "hold_for_wincon", True) and _wc and not _opening:
            _wc_in_hand = any(h["name"] == _wc for h in hand)
            _wc_need = max(float(getattr(s, "wincon_min_elixir", 9.0)) - (_m2 - 1.0),
                           float(next((h["cost"] for h in hand if h["name"] == _wc), 0)))
            # The push gate (v7.22) demands Giant cost + the cheapest follow-up card. Hold must use the SAME bar,
            # otherwise it releases at 8.0, cycles a 3-cost card at 8.4, and the Giant is never affordable again -
            # the "banked nothing, spent nothing" loop this whole block of code exists to prevent.
            if getattr(s, "push_needs_support_elixir", False):
                _supc = [h["cost"] for h in hand if h["name"] in ("Musketeer", "Archers", "Minions", "Mini P.E.K.K.A")]
                if _supc:
                    _wc_need = max(_wc_need, float(next((h["cost"] for h in hand if h["name"] == _wc), 5)) + min(_supc) - 0.5)
            # Hold only when the Giant is within reach of the current bar. Holding from 3 elixir froze the bot
            # for 12-40 s at a time (86% of all idle time in 11 recorded matches); holding from 6.5 costs a
            # couple of seconds and still banks the push.
            # HOLD BUDGET. Raising the bar to Giant+support (8.5) made the bot bank from 6.0, and block 37 logged
            # 407 s of idle across six games (worst single gap 45 s) with matches of 5 and 12 deploys. Waiting is
            # right for a few seconds and ruinous for forty: it hands the opponent a free lane while we sit on a
            # full bar. Cap the wait at 4 s, then play the cycle card and bank again on the next rotation.
            if _elapsed < _HOLD["last"] - 5.0:        # new match: elapsed restarts
                _HOLD["start"] = None
            _HOLD["last"] = _elapsed
            if _HOLD["start"] is None:
                _HOLD["start"] = _elapsed
            _hold_ok = (_elapsed - _HOLD["start"]) < float(getattr(s, "wincon_hold_budget", 4.0))
            if (_hold_ok and _wc_in_hand and e >= (_wc_need - 2.5) and e < _wc_need
                    and e < (9.4 if _m2 < 2 else 9.9)):
                return None
            _HOLD["start"] = None
        # v7.24: a mono-repeat is not a cycle. Prefer any other affordable card, and refuse to re-enter
        # inside cycle_min_gap seconds of the previous cycle deploy (defence is resolved earlier and is unaffected).
        _gap = float(getattr(s, "cycle_min_gap", 0.0) or 0.0)
        if _gap and (_elapsed - _LAST["t"]) < _gap:
            return None
        # NEVER cycle a spell. The old guard selected from `hand`, which contains Fireball, so a 4-elixir Fireball
        # was chosen as "the cheap card to dump" 70+ times and thrown at the enemy side with no target. The fix is
        # structural - candidates come from `troops`, which excludes every spell - and the empty set is handled
        # explicitly rather than falling back to the whole hand.
        _alt = [h for h in troops if h["cost"] <= e and h["name"] != _LAST["name"]]
        if not _alt:
            return None                     # nothing but spells (or a repeat) is playable: bank, do not waste one
        cheapest = min(_alt, key=lambda h: h["cost"])
        _LAST["name"] = cheapest["name"]
        _LAST["t"] = _elapsed
        target = getattr(s, "cycle_target", SAFE)
        why = f"{'OPENING ' if _opening else ''}CYCLE at {e} elixir"
        # v6.9: placement by role instead of one constant. A tank is worth sending to the bridge; a
        # ranged troop wants to stand behind whatever is already walking; cheap cycle cards go to the back
        # of the lane we are least likely to get punished in.
        if getattr(s, "cycle_split", False):
            lanes = getattr(s, "cycle_lanes", (330, 470))
            tw = [b for b in (state.get("enemy_towers") or []) if b.get("w")]
            if len(tw) >= 2:
                weak = min(tw, key=lambda b: b["w"])
                lane = 0 if weak["x"] < 400 else 1
            else:
                lane = _LANE["flip"]
                _LANE["flip"] ^= 1
            # per-card depth beats per-cost depth: the corpus says a 4-cost Giant belongs at the river while a
            # 4-cost Musketeer belongs at the back, so the card, not its price, decides the distance.
            y_by_name = getattr(s, "cycle_y_by_name", None) or {}
            y_by_cost = getattr(s, "cycle_y_by_cost", None) or {}
            y = y_by_name.get(cheapest["name"], y_by_cost.get(cheapest["cost"], getattr(s, "cycle_y", 900)))
            # v9.11: cycling at y=781 (the back of our half) neither defends nor pressures. 248 cycle deploys per
            # block landed there. Cap the depth so the card walks to the bridge and forces a response.
            _cap = getattr(s, "cycle_max_y", None)
            if _cap:
                y = min(int(y), int(_cap))
            target = (lanes[lane], y)
            why = (f"{'OPENING ' if _opening else ''}CYCLE at {e} elixir "
                   f"(lane {lane}, y={y} for cost {cheapest['cost']})")
        return {"card": cheapest, "target": target, "reason": why}

    return None


# --- v7.25: the same card cannot be deployed twice in a row --------------------------------------
# Block 41 logged "SUPPORT Minions" six times in ten seconds (t=187.8 189.2 193.7 198.4 199.4 200.9) on 4.45
# elixir. The hand reader reports hand_conf as low as 0.0-0.28, so after a deploy it still believes that slot is
# in hand and every rule - SUPPORT, COMBO, CYCLE - replays it. Guarding CYCLE alone was not enough: the card was
# re-entering through the support path. This is the last gate before a deploy is committed, so it covers every rule.
_LASTDEPLOY = {"name": None, "t": -1e9}
_MEMT = {"last": -1e9}      # v9.0: match clock at the last memory check, so a new match clears _RECENT
_RECENT = []                 # v9.0: the last cards actually deployed (8-card deck, 4-card cycle)
# v7.26: a deploy-rate budget. Every build measured here plays 11.6-17.2 cards/min; a human plays ~5. Spending each
# card the moment it is affordable is why elixir never banks into a push that survives a defence - 40-50 deploys of
# chip damage feed the counterpush. Defence is exempt (a late defence is simply lost tower HP); everything else is
# rationed inside a rolling 60 s window.
_RATE = {"log": []}


_CORPUS = None
_POLICY_NAME = {"Giant": "giant", "Knight": "knight", "Musketeer": "musketeer", "Mini P.E.K.K.A": "mini-pekka",
                "Archers": "archers", "Minions": "minions", "Spear Goblins": "spear-goblins", "Fireball": "fireball"}


def corpus_placement(name):
    """Back-of-house screen position for a card, from the 155k-battle fit. None when unfitted."""
    global _CORPUS
    if _CORPUS is None:
        try:
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "policy_il.json")
            with open(path) as fh:
                _CORPUS = json.load(fh).get("placements", {})
        except Exception as e:                      # a renamed key must not silently disable placements
            print(f"[corpus] placement fit unavailable: {e}")
            _CORPUS = {}
    key = _POLICY_NAME.get(name)
    if not key or key not in _CORPUS:
        return None
    return tuple(_CORPUS[key]["px"])


def decide(state, s) -> Optional[dict]:
    # v9.0 card-cycle memory. The hand reader reports hand_conf 0.0-0.28, and block 44-45 logs show it calling the
    # same card 6-8 times in ten seconds ("SUPPORT Archers" eight times in 30 s, "DEFEND Minions" five times in
    # 20 s). With an 8-card deck that is impossible: after a card is played you must play four others before it
    # returns. Enforcing that model costs nothing and removes a whole class of wasted elixir.
    mem = float(getattr(s, "cycle_memory", 0.0) or 0.0)
    t = float(state.get("elapsed") or 0.0)          # the match clock; also the key for resetting the memory

    # A new match resets `elapsed` to 0. Every clock-based guard below compares against a stored timestamp, and
    # carrying those across matches means the FIRST match poisons every later one: `_LAST["t"]` of 182 s makes
    # "elapsed - _LAST[\"t\"] < cycle_min_gap" true for the whole of the next game, so CYCLE never fires again.
    # Reset all of them together, as soon as the clock goes backwards.
    if t < _MEMT["last"] - 5.0:
        _RECENT.clear()
        _LAST["name"], _LAST["t"] = None, -1e9
        _LASTDEPLOY["name"], _LASTDEPLOY["t"] = None, -1e9
        _RATE["log"].clear()
        _HOLD["start"] = None
        _DEFER_BANK["start"] = None
        _LOWCONF["slot"], _LOWCONF["t"] = None, -1e9
    _MEMT["last"] = t

    if mem:
        blocked = set(_RECENT[-int(mem):])
        hand = state.get("hand") or []
        allow = [h for h in hand if h.get("name") not in blocked]
        if not allow and hand:
            # every card blocked: the model has drifted (deck reshuffle, missed deploy, or a bad hand read).
            # Clearing is safer than freezing - a frozen bot leaks elixir, which is what lost block 45.
            _RECENT.clear()
            allow = hand
        # Mutate the live state dict and restore the hand afterwards: a shallow copy would silently drop the
        # side effects _decide writes back (state["_hurt"], state["_last_play"], ...).
        if allow is not hand:
            state["hand"] = allow
            d = _decide(state, s)
            state["hand"] = hand
        else:
            d = _decide(state, s)
    else:
        d = _decide(state, s)
    if not d:
        return d
    name = d["card"]["name"]
    reason = str(d.get("reason", ""))
    gap = float(getattr(s, "same_card_gap", 2.0) or 0.0)
    if t < _LASTDEPLOY["t"] - 5.0:
        _LASTDEPLOY["name"], _LASTDEPLOY["t"] = None, -1e9
    if (gap and "LOW-CONF" not in reason
            and name == _LASTDEPLOY["name"] and (t - _LASTDEPLOY["t"]) < gap):
        return None
    is_def = reason.startswith("DEFEND")

    # one-crown discipline: a destroyed tower leaves the list, so fewer than two enemy towers means we already
    # hold a tower. From that point the game is won by defending it, not by trading into a second push.
    if getattr(s, "one_crown_hold", False) and not is_def:
        tw = state.get("enemy_towers") or []
        if len([b for b in tw if b.get("w")]) < 2:
            return None

    # defence must answer the threat where it is; everything else uses the corpus placement
    # Only PUSH and CYCLE take the corpus position. SUPPORT/COMBO must land where the push actually is - the
    # modal Musketeer tile is (419,1166), the back wall, which is right for a fresh cycle and useless as support.
    if (getattr(s, "use_corpus_placement", False) and not is_def
            and (reason.startswith("PUSH") or reason.startswith("CYCLE") or reason.startswith("OPENING"))):
        px = corpus_placement(name)
        if px:
            # v9.11: the corpus tile for a cycle card is (x, 781) - the back wall. Capping the depth here, after
            # the corpus override, is the only place that reaches the real deploy target.
            cy = int(px[1])
            _cap = getattr(s, "cycle_max_y", 0) if reason.startswith("CYCLE") else 0
            if _cap:
                cy = min(cy, int(_cap))
            d["target"] = (px[0], cy)
            d["reason"] = reason + f" [corpus {px[0]},{px[1]}]"

    # v9.13: the cycle depth cap must cover every cycle-like rule, not just reasons that literally start with
    # "CYCLE". The override above only reaches PUSH/CYCLE/OPENING, while `LOW-CONF CYCLE` keeps the target it was
    # born with - y=900, the back wall. Measured on the 21-match block: 179 of 195 deploys were LOW-CONF CYCLE at a
    # 900 median, roughly a third of all elixir spent where it reaches the fight after the fight is over. A blind
    # Knight at the bridge is at least a counter-push; at the back wall it is 3 elixir thrown away.
    _cap_all = int(getattr(s, "cycle_max_y", 0) or 0)
    if _cap_all and not is_def and "CYCLE" in reason:
        _tx, _ty = d.get("target", (400, 900))
        if int(_ty) > _cap_all:
            d["target"] = (_tx, _cap_all)

    cap = float(getattr(s, "max_deploys_per_min", 0.0) or 0.0)
    if cap:
        log = _RATE["log"]
        log[:] = [(tt, dd) for tt, dd in log if t - tt < 60.0]
        total = len(log)
        defends = sum(1 for _, dd in log if dd)
        if is_def:
            if defends >= float(getattr(s, "max_defends_per_min", 16.0)):
                return None
        elif total >= cap:
            return None
        log.append((t, is_def))

    _LASTDEPLOY["name"], _LASTDEPLOY["t"] = name, t
    if mem:
        _RECENT.append(name)
        if len(_RECENT) > 16:
            del _RECENT[:8]
    return d
