"""Evaluate the DEVICE cell planner (autoplay/cell_planner.py) inside the offline replay harness.

Why this file exists: `search_policy.py` is a separate implementation from the one the tablet runs. The
survivability term was added to `search_policy.py` only, so the v6.8.0 live series measured the old score.
This experiment drives the real planner — pixel-state adapter included — so the number quoted for a device
version and the code that plays it cannot diverge again.

    N_MATCHES=10 python exp6_cellsearch.py                 # smoke
    N_MATCHES=60 python exp6_cellsearch.py                 # the H1-style measurement
    CRA_PLANNER_LEGACY=1 N_MATCHES=60 python exp6_cellsearch.py   # the v6.8.0 planner, for comparison

Primary metric is damage dealt, per docs/NEXT-STEPS.md; the win column is a proxy (the scripted opponent
cannot react to our pushes). `cells` is the collapse check: distinct chosen cells over one planning pass for
all eight deck cards.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))

import sim as S
import strategies as ST
from autoplay import cell_planner

CELL_W, CELL_H = 800.0, 1340.0
TILES_X, TILES_Y = 18.0, 32.0


def _px(tx, ty):
    return (tx * (CELL_W / TILES_X), (TILES_Y - ty) * (CELL_H / TILES_Y))


def screen_state(v):
    """Turn a sim View into the pixel state autoplay.cell_planner.refine() consumes."""
    hand = [dict(name=h["name"], cost=h["cost"], slot=i) for i, h in enumerate(v.me["hand"])]
    ours = []
    for u in v.my_units:
        if u["kind"] != "TROOP":
            continue
        x, y = _px(u["tx"], u["ty"])
        ours.append(dict(x=x, y=y, w=40, name=u["card"], side="ours"))
    foes = []
    for u in v.foe_units:
        if u["kind"] != "TROOP":
            continue
        x, y = _px(u["tx"], u["ty"])
        foes.append(dict(x=x, y=y, w=40, name=u["card"]))

    def bars(towers):
        out = []
        for t in towers:
            slot = 1 if t["tower_slot"] == 1 else 2 if t["tower_slot"] == 2 else 0
            if slot == 0:
                continue
            w = 83.0 * t["hp"] / max(1, t["max_hp"])
            out.append(dict(x=200 if slot == 1 else 600, w=w))
        return out

    return dict(elixir=v.me["elixir"], hand=hand, enemy_units=foes, all_units=ours,
                our_towers=bars(v.my_towers), enemy_towers=bars(v.foe_towers))


def cell_policy(base):
    """Rules pick the card; the device planner picks the cell. Everything else is the base policy."""
    stats = {"calls": 0, "refined": 0, "fallback": 0, "changed": 0}

    def p(team, st, v, rng):
        act = base(team, st, v, rng)
        stats["calls"] += 1
        if not act:
            return act
        card, tx, ty = act
        try:
            state = screen_state(v)
            fallback = cell_planner.to_screen(tx, ty)
            px, py = cell_planner.refine(state, team, card, fallback)
        except Exception as e:
            stats["fallback"] += 1
            return act
        sx, sy = cell_planner.to_sim(px, py)
        if (px, py) == fallback:
            stats["fallback"] += 1
        else:
            stats["refined"] += 1
        if abs(sx - tx) > 0.3 or abs(sy - ty) > 0.3:
            stats["changed"] += 1
        return (card, min(17.0, max(1.0, sx)), min(31.0, max(1.0, sy)))

    p.stats = stats
    p.name = "cells-" + getattr(base, "name", "base")
    return p


def collapse_check():
    """One planning pass for all eight cards from an identical opening state."""
    import runner as R
    g = S.Sim(seed=0)
    v = R.View(g, 0)
    v.me["elixir"] = 10.0
    state = screen_state(v)
    cells = []
    cell_planner.reset_match()
    for card in S.OUR_DECK:
        state["hand"] = [dict(name=card, cost=S.card_info(card)["elixir"], slot=0)]
        px, py = cell_planner.refine(state, 0, card, (250, 900))
        cells.append((card, px, py))
    return cells


def main():
    import replay_opponents as RO

    n = int(os.environ.get("N_MATCHES", "20"))
    mode = "legacy" if cell_planner.LEGACY else "fixed"
    reps = RO.load_replays(limit=n)
    base = ST.make_policy(allowed=ST.ALL, use_push=False, name="cycle")

    cells = collapse_check()
    distinct = len({(x, y) for _, x, y in cells})
    print(f"planner={mode} horizon={cell_planner.HORIZON} opponents={len(reps)}")
    print("collapse check: " + " ".join(f"{c}@{x},{y}" for c, x, y in cells))
    print(f"distinct cells for the 8-card deck: {distinct}/8\n")

    arms = [("cycle only", base), (f"cycle+cell ({mode})", cell_policy(base))]
    print(f"{'arm':22} {'win%':>6} {'W/D/L':>10} {'dmg+':>7} {'dmg-':>7} {'s':>6}  notes")
    print("-" * 82)
    for label, pol in arms:
        t0 = time.time()
        r = RO.evaluate(pol, reps)
        note = ""
        s = getattr(pol, "stats", None)
        if s and "refined" in s:
            note = f"refined={s['refined']} fallback={s['fallback']} moved={s['changed']}"
        print(f"{label:22} {r['win_rate']*100:6.1f} {r['wins']:3}/{r['draws']:2}/{r['losses']:3} "
              f"{r['dealt']:7.0f} {r['lost']:7.0f} {time.time()-t0:6.1f}  {note}")
    usage = cell_planner.plan_stats()["usage"]
    top = sorted(usage.items(), key=lambda kv: -kv[1])[:5]
    print(f"\ncells used: {len(usage)} distinct; most frequent: " +
          ", ".join(f"{c} x{n}" for c, n in top))


if __name__ == "__main__":
    main()
