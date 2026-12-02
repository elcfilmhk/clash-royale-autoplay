"""Opponents drawn from real human play (the HuggingFace replay corpus), played in RoyaleSim.

Why: the reference opponent in `leaderboard.py` is a policy I wrote, so "cycle-only beats it" mostly says
"cycle-only beats my own Giant habit". The corpus has 5,000 real battles with per-play card, arena cell and
tick, so a candidate can be measured against **what people actually do** at ~5.9 matches/s instead of
15-25 ladder matches/hour.

Method: for each replay, the `opponent` side's plays (tick, card, x, y) become a scripted policy driving
team 1; our candidate drives team 0. Their deck is the set of cards they actually played. Plays are issued
at their recorded ticks, so timing, lane choice and ordering are the human's, not a model's.

    python replay_opponents.py            # N=100 replays per arm
    N_MATCHES=300 python replay_opponents.py

STATUS (2026-12-03): the **damage-conceded columns are the usable signal**; the win column is not. The
scripted side has no reaction model, and its defence fallback was measured never to find an enemy unit in
its own half (0 of 147k calls on one replay), so every candidate appears to win ~100%. Treat this file as
"how much damage does a candidate concede to 200 real human attack sequences", at ~5-8 matches/s.

Caveat: a replay gives the *actions*, not the state that motivated them (our candidate's own play diverges,
so the human's later plays are no longer "correct" for the new board). This measures "does the candidate
cope with real play patterns", not "replay the game exactly".
"""
import json
import os
import sys
import random
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import sim as S
import strategies as ST

DATA = os.environ.get("CRA_REPLAYS", os.path.expanduser(
    "~/.hermes/cache/scratch/cra-strategy/02-work/il_actions0.parquet"))
TILE = 18000


def _norm(s):
    return "".join(ch for ch in str(s).lower() if ch.isalnum())


_CATALOGUE = None


def card_map():
    """slug ('mini-pekka') -> catalogue name ('MiniPekka')."""
    global _CATALOGUE
    if _CATALOGUE is None:
        rows = S.catalogue()
        _CATALOGUE = {_norm(r[0]): r[0] for r in rows}
    return _CATALOGUE


def load_replays(limit=None, min_plays=8):
    df = pd.read_parquet(DATA)
    df = df[df["kind"].eq("play_card") & df["inside_18x32_arena"]]
    cmap = card_map()
    out = []
    for tag, g in df.groupby("replay_tag"):
        opp = g[g["side"].eq("opponent")].sort_values("replay_tick_20hz")
        if len(opp) < min_plays:
            continue
        plays = []
        for _, r in opp.iterrows():
            name = cmap.get(_norm(r["card_key"]))
            if name is None:
                continue
            plays.append((int(r["replay_tick_20hz"]), name, float(r["grid_x"]), float(r["grid_y"])))
        if len(plays) < min_plays:
            continue
        deck = []
        for _, name, _, _ in plays:
            if name not in deck:
                deck.append(name)
        if len(deck) != 8:
            continue                      # a simulator deck must be exactly 8 cards
        out.append(dict(tag=tag, plays=plays, deck=deck))
        if limit and len(out) >= limit:
            break
    return out


def _defend_or_none(v):
    """Cheapest troop in front of our deepest unit in their half (used when no recorded play is due)."""
    if v.team != 1:
        return None
    foes = [u for u in v.foe_units if u["kind"] == "TROOP" and u["ty"] > 16]
    if not foes:
        return None
    deep = max(foes, key=lambda u: u["ty"])
    hand = sorted([h for h in v.me["hand"] if h["kind"] == "TROOP"], key=lambda h: h["cost"])
    for h in hand:
        if v.me["elixir"] + 1e-9 >= h["cost"]:
            ty = min(31.0, max(16.5, deep["ty"] + 0.9))
            return (h["name"], deep["tx"], ty)
    return None


def replay_policy(plays, defend=True):
    """Issue the human's plays at their recorded ticks (team 1).

    `defend=True` adds the one thing a replay cannot know: how that player answers *our* push. With no
    due recorded play, they put their cheapest affordable troop in front of the deepest of our units in
    their half. Without it the scripted side ignores our attacks and every candidate wins ~100%.
    """
    idx = {"i": 0}

    def p(team, st, v, rng):
        tick = st["tick"]
        i = idx["i"]
        if i >= len(plays):
            return _defend_or_none(v)
        t, card, gx, gy = plays[i]
        if tick < t + 100:            # 100 ticks of opening delay, same as the sim's first legal tick
            return _defend_or_none(v)
        idx["i"] = i + 1              # this play is due: issue it once
        if card not in [h["name"] for h in v.me["hand"]]:
            return None
        # replay grid (x 0..18, y 0..32, team at the bottom) -> sim coordinates for team 1
        x = max(1.0, min(17.0, gx))
        y = max(1.0, min(31.0, gy))
        idx["i"] = i + 1
        return (card, x, y)

    p.plays = plays
    return p


def play(policy, replay, seed=0, ticks=6000):
    g = S.Sim(ST.ALL, replay["deck"], seed=seed, command_delay_ticks=0)
    pols = {0: policy, 1: replay_policy(replay["plays"])}
    rngs = {0: random.Random(seed), 1: random.Random(seed + 1)}
    next_decide = 100
    while g.state()["tick"] < ticks:
        st = g.state()
        if st["game_over"]:
            break
        if st["tick"] >= next_decide:
            next_decide += 20
            cmds = []
            for team in (0, 1):
                v = __import__("runner").View(g, team)
                try:
                    act = pols[team](team, st, v, rngs[team])
                except Exception:
                    act = None
                if not act:
                    continue
                names = [h["name"] for h in v.me["hand"]]
                if act[0] not in names:
                    continue
                slot = names.index(act[0])
                if v.me["elixir"] + 1e-9 < S.card_info(act[0])["elixir"]:
                    continue
                x, y = int(act[1] * TILE), int(act[2] * TILE)
                if not g.legal(team, slot, x, y):
                    continue
                cmds.append((team, slot, x, y))
            if cmds:
                g.step(cmds, 1)
            else:
                g.step([], 1)
        else:
            g.step([], 1)
    st = g.state()
    return dict(winner=st["winner"], crowns=[p["crowns"] for p in st["players"]],
                dealt=sum(st["players"][1]["tower_max_hp"][i] - st["players"][1]["tower_hp"][i]
                          for i in range(3)),
                lost=sum(st["players"][0]["tower_max_hp"][i] - st["players"][0]["tower_hp"][i]
                         for i in range(3)))


def evaluate(policy, replays, verbose=True):
    W = D = L = 0
    dealt = lost = 0
    t0 = time.time()
    for i, rep in enumerate(replays):
        r = play(policy, rep, seed=i)
        w = r["winner"]
        if w == 0:
            W += 1
        elif w in (-1, None):
            D += 1
        else:
            L += 1
        dealt += r["dealt"]
        lost += r["lost"]
    n = len(replays)
    return dict(n=n, wins=W, draws=D, losses=L, win_rate=W / n,
                dealt=dealt / n, lost=lost / n, secs=time.time() - t0)


def main():
    n = int(os.environ.get("N_MATCHES", "100"))
    replays = load_replays(limit=n)
    print(f"replay opponents: {len(replays)} real battles from {os.path.basename(DATA)}")
    arms = [
        ("v5.0.0 rules", ST.reference()),
        ("v6 cycle-control", __import__("leaderboard").v6_cycle_control()),
        ("cycle only", ST.make_policy(allowed=ST.ALL, use_push=False, name="cycle")),
    ]
    print(f"\n{'arm':22} {'win%':>6} {'W/D/L':>10} {'dmg+':>7} {'dmg-':>7} {'matches/s':>10}")
    print("-" * 70)
    out = []
    for label, pol in arms:
        r = evaluate(pol, replays)
        out.append((label, r))
        print(f"{label:22} {r['win_rate']*100:6.1f} {r['wins']:3}/{r['draws']:2}/{r['losses']:3} "
              f"{r['dealt']:7.0f} {r['lost']:7.0f} {r['n']/r['secs']:10.1f}")
    with open(os.path.join(os.path.dirname(__file__), "replay_opponents.json"), "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
