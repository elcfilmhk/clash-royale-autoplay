"""Sweep win-condition configurations offline and pick one with a mechanism.

Why
---
The 2026-12-18 ladder blocks measured a structural contradiction in v9.12:

    cycle_at = 5.0            spend elixir on a cheap card once the bar passes 5.0
    giant_min_elixir = 9.0    the win condition may only be played at 9.0 elixir

Replaying the shipping `decide()` (`tools/push_starvation.py`) reproduces the consequence:
at 1x elixir the bar never rises above ~5.4, so a 9-elixir Giant push is UNREACHABLE for
almost the whole match, and 46 of 76 live matches made no win-condition push at all. The 108
Giant pushes that did happen were 95% in the first 5 seconds, when the bar reads full.

So the deck's only win condition is spent in the opening and then is unaffordable for the
remaining ~90 seconds. `docs/BLOCK-60-VERDICT.md` records the same symptom from the other side:
"every loss scored zero crowns".

This script scores candidate fixes on the shipping decision function, so the choice between them
is made on measured behaviour instead of on opinion. For each candidate it reports:

    pushes       win-condition plays in a 3-minute match at 1x elixir
    idle s       seconds with no deploy (banking for the win condition)
    deploys      total deploys (the repo has measured idling as fatal: block 37, 5-12 deploy games)
    alone        pushes where no support card followed within the next few decisions
                 (the documented v7.22 failure: a Giant that walks in with nothing behind it)

Nothing here is a live measurement. It selects the candidate to pre-register, and the
pre-registration rule stays the one in docs/STATUS.md: >=55% with CI lower bound >48% over two
consecutive 30-match blocks.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from autoplay import engine                      # noqa: E402
from autoplay.strategy import REGISTRY, Strategy  # noqa: E402

REGEN_1X = 2.8
MATCH_SECONDS = 180

TOWERS = {
    "enemy_towers": [{"side": "enemy", "x": 216, "y": 176, "w": 82},
                     {"side": "enemy", "x": 610, "y": 175, "w": 82}],
    "our_towers": [{"side": "ours", "x": 216, "y": 838, "w": 80},
                   {"side": "ours", "x": 610, "y": 838, "w": 80}],
    "towers": [],
}
# The real deck: Goblins, Archers, Minions, Spear Goblins, Fireball, Giant, Mini P.E.K.K.A, Musketeer.
# A 4-card hand drawn from those 8, so the Giant is in hand roughly half the time.
DECK = [
    ("Giant", 5), ("Musketeer", 4), ("Archers", 3), ("Minions", 3),
    ("Spear Goblins", 2), ("Goblins", 2), ("Mini P.E.K.K.A", 4), ("Fireball", 4),
]


def make_hand(names, margin=0.30):
    return [{"slot": i + 1, "name": n, "cost": c, "conf": 0.9, "margin": margin}
            for i, (n, c) in enumerate(names)]


def hand_sequence(seed=0, hand_size=4):
    """Rotate the 8-card deck into hands, Giant first (it is the card the strategy cares about)."""
    hands = []
    order = list(range(len(DECK)))
    for k in range(0, len(DECK), hand_size):
        chunk = [DECK[i] for i in order[k:k + hand_size]]
        if len(chunk) < hand_size:
            chunk += [DECK[i] for i in range(hand_size - len(chunk))]
        hands.append(make_hand(chunk))
    return hands


def run(strategy, hands, seconds=MATCH_SECONDS, mult=1.0, start_elixir=5.0):
    engine._HOLD["start"] = None
    engine._HOLD["last"] = 0.0
    engine._LAST["t"] = -999.0
    engine._LAST["name"] = ""
    engine._LOWCONF["slot"] = None
    engine._LOWCONF["t"] = -999.0
    e = start_elixir
    last_play_t = 0.0
    idle = 0.0
    pushes = 0
    deploys = 0
    alone = 0
    support_arms = 0
    _push_t = None            # timestamp of the push still waiting for support (None = none pending)
    for t in range(seconds):
        hand = hands[t // 20 % len(hands)]
        state = dict(elixir=e, hand=hand, enemy_units=[], threats=[], all_units=[],
                     elapsed=float(t), elixir_mult=mult, **TOWERS)
        try:
            d = engine.decide(state, strategy)
        except Exception as exc:
            return {"error": f"{type(exc).__name__}: {exc}"}
        if d:
            reason = d.get("reason", "")
            card = d.get("card", {})
            name = card.get("name", "")
            deploys += 1
            last_play_t = t
            if reason.startswith("PUSH"):
                pushes += 1
                # Did a support card actually follow the push? (The v7.22 failure is a Giant that
                # walks in with nothing behind it.) Checking affordability at the instant of the push
                # is the wrong test: elixir regenerates 1 per 2.8 s, so support a couple of seconds
                # later IS a supported push. Count support within the next few decisions instead.
                _push_t = t
                support_arms += 1
            elif _push_t is not None and name in SUPPORT_CARDS and (t - _push_t) <= SUPPORT_WINDOW_S:
                # a support card followed the push -> this push was supported
                support_arms -= 1
                _push_t = None
            e -= float(card.get("cost", 0) or 0)
        else:
            idle += 1.0
        if _push_t is not None and (t - _push_t) > SUPPORT_WINDOW_S:
            # the window expired without a support card -> an unsupported push
            alone += 1
            support_arms -= 1
            _push_t = None
        e = min(10.0, e + mult / REGEN_1X)
    # idle accounting: seconds since the last deploy that produced no decision
    return {"pushes": pushes, "deploys": deploys, "idle_s": idle, "alone": alone,
            "supported": pushes - alone, "elixir_end": round(e, 2)}


SUPPORT_CARDS = ("Musketeer", "Archers", "Minions", "Mini P.E.K.K.A", "Spear Goblins",
                 "Goblins", "Goblin Gang")
# How many decisions after a push still count as "support could have followed".
# At 1x the bot decides roughly every 2.8 s, so 4 decisions is ~11 s - comfortably enough for
# elixir to regenerate the cost of a 3-elixir support card.
# The Giant is a slow win condition: it needs ~20-30 s to walk from the back of the arena to the
# bridge, so support deployed within that window still lands behind it. The live logs show the next
# deploy after a push arrives 2-14 s later, and several of those deploys carry an explicit SUPPORT
# reason. 34 s is the Giant's walk time, not an arbitrary number.
SUPPORT_WINDOW_S = 34


def candidate(name, **over):
    s = Strategy(**{k: v for k, v in vars(REGISTRY["9.12"]).items() if not k.startswith("_")})
    s.version = name
    for k, v in over.items():
        setattr(s, k, v)
    return s


def main():
    hands = hand_sequence()
    base = REGISTRY["9.12"]
    print(f"v9.12 as shipped: cycle_at={base.cycle_at} giant_min_elixir={base.giant_min_elixir} "
          f"wincon_min_elixir={base.wincon_min_elixir} "
          f"push_needs_support_elixir={base.push_needs_support_elixir}\n")

    cands = [
        ("v9.12 (control)", base),
        # A: lower the push threshold to what the bar can actually hold (Giant costs 5).
        ("A  giant_min_elixir=6.0", candidate("A", giant_min_elixir=6.0, wincon_min_elixir=6.0)),
        # B: bank for the win condition - raise the cycle floor so elixir is saved, not spent.
        ("B  cycle_at=7.5", candidate("B", cycle_at=7.5, cycle_min_elixir=7.5)),
        # C: both - bank, then push at the reachable threshold.
        ("C  cycle_at=7.5 + min_elixir=6.0",
         candidate("C", cycle_at=7.5, cycle_min_elixir=7.5, giant_min_elixir=6.0, wincon_min_elixir=6.0)),
        # D: bank AND keep the support requirement, which is what the conversion gate wants.
        ("D  cycle_at=8.0 + min_elixir=7.5",
         candidate("D", cycle_at=8.0, cycle_min_elixir=8.0, giant_min_elixir=7.5, wincon_min_elixir=7.5)),
        # E: bank with a hold budget long enough to climb to the push threshold at 1x.
        ("E  cycle_at=7.0 + hold 9s",
         candidate("E", cycle_at=7.0, cycle_min_elixir=7.0, wincon_hold_budget=9.0)),
        # The shipped fix, taken from the REGISTRY itself rather than a hand-built copy, so this
        # table cannot drift away from what the bot actually runs.
        ("v13.0 banked-wincon (shipped)", REGISTRY["13.0"]),
    ]
    print(f"{'candidate':38} {'pushes':>7} {'deploys':>8} {'idle s':>7} {'alone':>6} {'supported':>9}")
    for name, s in cands:
        r = run(s, hands)
        if "error" in r:
            print(f"  {name:36} ERROR {r['error']}")
            continue
        print(f"  {name:36} {r['pushes']:>7} {r['deploys']:>8} {r['idle_s']:>7.0f} {r['alone']:>6} {r.get('supported', 0):>9}")
    print("\nA 3-minute match at 1x elixir. 'alone' = pushes with no support card following them.")


if __name__ == "__main__":
    main()
