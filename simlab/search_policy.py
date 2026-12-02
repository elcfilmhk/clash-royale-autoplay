"""1-ply search planner: enumerate candidate plays, roll each forward in RoyaleSim, play the best.

Evidence this is worth doing (itzik123's measured report): one-ply lookahead added **+0.319 win rate**
against a heuristic opponent (0.625 -> 0.944, 160 paired matches, p=5.6e-12), while distilling search back
into a policy added only +0.045. Our rule policies top out around 45-67% depending on the opponent, so a
rollout that scores each candidate by its actual outcome is the cheapest remaining edge.

Mechanics
  * clone: `Battle.save()` returns an exact snapshot (bytes); a worker `Battle` restores it with `load()`
  * candidates: every affordable hand card x the cells that matter (back cycle, bridge, in front of the
    deepest threat, behind our lead unit)
  * score: enemy tower HP removed - our tower HP removed, over a short horizon (~3 s)

    python search_policy.py            # A/B vs the replay opponents
"""
import os
import sys

import royalesim

sys.path.insert(0, os.path.dirname(__file__))
import sim as S
import strategies as ST

HORIZON = int(os.environ.get("SEARCH_HORIZON", "60"))     # ticks rolled forward (60 = 3 s)


class Roller:
    """A reusable Battle used only to replay snapshots."""

    def __init__(self):
        self.b = royalesim.Battle(card_names=None, slot_of_k=[[0, 1, 2], [0, 1, 2]])

    def score(self, blob, team, slot, x, y, horizon=HORIZON):
        """Tower damage +/- board presence.

        A 3 s horizon is too short to see a back-row deployment reach a tower, so pure tower damage
        rejects *every* candidate and the planner idles (measured: 178 damage dealt in 20 matches).
        Board presence — the HP we have on the field versus theirs — is what a placement buys in the
        short run, so it gets its own term.
        """
        b = self.b
        b.load(blob)
        before = self._towers(b)
        try:
            b.step([(team, slot, x, y)], 1)
        except Exception:
            return None
        b.step([], max(0, horizon - 1))
        after = self._towers(b)
        mine = 0 if team == 0 else 1
        dealt = sum(before[1 - mine]) - sum(after[1 - mine])
        lost = sum(before[mine]) - sum(after[mine])
        hp_us, hp_them = self._troop_hp(b, mine)
        presence = hp_us - hp_them
        # Survivability: a unit that is still alive at the horizon is worth more than a unit that traded
        # itself for nothing. Without this term the planner prefers the most forward cell every time (live
        # v6.4.0: every card to (286,630), 0 damage dealt, 0W/1L). Weighted below tower damage so a real
        # hit still wins, but high enough that "walks in and dies" stops being free.
        survived = hp_us if hp_us > 0 else 0.0
        return 3.0 * (dealt - lost) + 0.15 * presence + 0.5 * survived

    @staticmethod
    def _troop_hp(b, mine):
        import json
        st = json.loads(b.state_json())
        F = royalesim.ENTITY_FIELDS
        us = them = 0.0
        for e in st["entities"]:
            d = dict(zip(F, e))
            if d["card_id"] < 0:          # towers / placeholders
                continue
            if d["team"] == mine:
                us += d["hp"]
            else:
                them += d["hp"]
        return us, them

    @staticmethod
    def _towers(b):
        import json
        st = json.loads(b.state_json())
        return [p["tower_hp"] for p in st["players"]][:2]


def candidates(v, team, e):
    """(card, tile_x, tile_y) options worth simulating."""
    hand = [h for h in v.me["hand"] if h["cost"] <= e + 1e-9]
    mine = [u for u in v.units if u["team"] == team and u["kind"] == "TROOP"]
    foes = [u for u in v.units if u["team"] != team and u["kind"] == "TROOP"]
    threats = [f for f in foes if (f["ty"] < 16 if team == 0 else f["ty"] > 16)]
    out = []
    back_y = 4.5 if team == 0 else 27.5
    bridge_y = 15.0 if team == 0 else 17.0
    for h in hand:
        name = h["name"]
        spell = S.card_info(name)["card_kind"] == "SPELL"
        out.append((name, 6.0, back_y))                       # cycle
        if not spell:
            out.append((name, 6.5, bridge_y))                 # pressure
            out.append((name, 11.5, bridge_y))
        if threats:
            t = max(threats, key=lambda u: u["hp"])
            out.append((name, t["tx"], t["ty"] + (1.2 if team == 0 else -1.2)))   # defend
        if foes and spell:
            cx = sum(f["tx"] for f in foes) / len(foes)
            cy = sum(f["ty"] for f in foes) / len(foes)
            out.append((name, cx, cy))                        # spell on the cluster
        lead = [u for u in mine if (u["ty"] > 16 if team == 0 else u["ty"] < 16)]
        if lead and not spell:
            u = max(lead, key=lambda x: x["ty"] if team == 0 else -x["ty"])
            out.append((name, u["tx"], u["ty"] + (-1.2 if team == 0 else 1.2)))  # support
    return out[:24]


def make_search_policy(horizon=HORIZON, name="search-1ply", fallback=None, min_gain=-1e9):
    stats = {"calls": 0, "sims": 0, "chosen": 0, "fallback": 0}

    def p(team, st, v, rng):
        stats["calls"] += 1
        g = v.game
        try:
            blob = g.b.save()
        except Exception:
            blob = None
        if blob is None:
            stats["fallback"] += 1
            return fallback(team, st, v, rng) if fallback else None
        roller = _ROLLER
        best = None
        best_score = None
        names = [h["name"] for h in v.me["hand"]]
        for card, tx, ty in candidates(v, team, v.me["elixir"]):
            if card not in names:
                continue
            slot = names.index(card)
            x, y = int(tx * S.TILE), int(ty * S.TILE)
            if not g.legal(team, slot, x, y):
                continue
            sc = roller.score(blob, team, slot, x, y, horizon)
            stats["sims"] += 1
            if sc is None:
                continue
            if best_score is None or sc > best_score:
                best_score, best = sc, (card, tx, ty)
        if best is None or (best_score is not None and best_score <= min_gain):
            stats["fallback"] += 1
            return fallback(team, st, v, rng) if fallback else None
        stats["chosen"] += 1
        return best

    p.stats = stats
    p.name = name
    return p


_ROLLER = Roller()


if __name__ == "__main__":
    import replay_opponents as RO
    import time

    n = int(os.environ.get("N_MATCHES", "40"))
    reps = RO.load_replays(limit=n)
    print(f"search planner: horizon {HORIZON} ticks, {len(reps)} replay opponents")
    arms = [
        ("cycle only", ST.make_policy(allowed=ST.ALL, use_push=False, name="cycle")),
        ("v5 rules", ST.reference()),
        ("search 1-ply", make_search_policy()),
    ]
    print(f"\n{'arm':16} {'win%':>6} {'W/D/L':>10} {'dmg+':>7} {'dmg-':>7} {'s':>6}")
    print("-" * 60)
    for label, pol in arms:
        t0 = time.time()
        r = RO.evaluate(pol, reps)
        extra = ""
        if hasattr(pol, "stats") and pol.stats.get("sims"):
            extra = f"  sims/decision={pol.stats['sims']/max(1,pol.stats['calls']):.1f}"
        print(f"{label:16} {r['win_rate']*100:6.1f} {r['wins']:3}/{r['draws']:2}/{r['losses']:3} "
              f"{r['dealt']:7.0f} {r['lost']:7.0f} {time.time()-t0:6.1f}{extra}")
