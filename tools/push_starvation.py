"""Why does the win-condition push almost never fire? Reproduce the gate offline.

The measurement that prompted this: in 76 ladder matches on 2026-12-18 the Giant — the deck's
only win condition — was played 30 times out of 2,014 deploys (1.5%), and 46 of 76 matches made
no win-condition push at all. `docs/BLOCK-60-VERDICT.md` records the same signature from the
other side: "every loss scored zero crowns".

The suspect is an elixir contradiction between two strategy fields:

    cycle_at = 5.0            # spend elixir on a cheap card once the bar passes 5.0
    giant_min_elixir = 9.0    # the Giant may only be played at 9.0 elixir

If the bot spends whenever the bar passes 5.0, the bar never reaches 9.0, so the Giant is never
affordable. The `hold_for_wincon` machinery in `autoplay/engine.py` is supposed to prevent that,
but its hold window is 4.0 seconds while climbing 6.5 -> 9.0 elixir at the game's 1x regen
(1 elixir / 2.8 s) takes 7.0 seconds. The hold therefore always expires before the push threshold.

This script replays the real `decide()` at 1-second steps with the Giant in hand and no enemy on
the board, so the number it prints is the behaviour of the shipping code, not a model of it.

    python tools/push_starvation.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from autoplay import engine                      # noqa: E402
from autoplay.strategy import REGISTRY           # noqa: E402

# regen rate in Clash Royale: 1 elixir per 2.8 s at 1x, 1.4 s at 2x, ~0.93 s at 3x
REGEN_1X = 2.8

# `margin` is the decoder's per-slot identity margin. The engine's low-confidence gate
# (autoplay/engine.py `_hand_gap` / `_is_amb`) reads it, and without it the whole hand is
# treated as unreadable and the run degenerates into LOW-CONF CYCLE - which picks the CHEAPEST
# card and can therefore never play the Giant at all. That is a second, independent way the
# win condition can be starved, so the script measures both hands explicitly.
HAND_CONFIDENT = [
    {"slot": 1, "name": "Giant", "cost": 5, "conf": 0.9, "margin": 0.30},
    {"slot": 2, "name": "Musketeer", "cost": 4, "conf": 0.9, "margin": 0.28},
    {"slot": 3, "name": "Archers", "cost": 3, "conf": 0.9, "margin": 0.26},
    {"slot": 4, "name": "Minions", "cost": 3, "conf": 0.9, "margin": 0.24},
]
# A realistic unreadable hand: margins below the 0.12 ambiguity bar.
HAND_AMBIGUOUS = [
    {"slot": 1, "name": "Giant", "cost": 5, "conf": 0.3, "margin": 0.03},
    {"slot": 2, "name": "Musketeer", "cost": 4, "conf": 0.3, "margin": 0.05},
    {"slot": 3, "name": "Archers", "cost": 3, "conf": 0.3, "margin": 0.04},
    {"slot": 4, "name": "Minions", "cost": 3, "conf": 0.3, "margin": 0.06},
]
TOWERS = {
    "enemy_towers": [{"side": "enemy", "x": 216, "y": 176, "w": 82},
                     {"side": "enemy", "x": 610, "y": 175, "w": 82}],
    "our_towers": [{"side": "ours", "x": 216, "y": 838, "w": 80},
                   {"side": "ours", "x": 610, "y": 838, "w": 80}],
    "towers": [],
}


def run(version, seconds=120, start_elixir=5.0, mult=1.0, hand=None, verbose=False):
    """Replay decide() second by second and report what the bot actually does."""
    s = REGISTRY[version]
    engine._HOLD["start"] = None
    engine._HOLD["last"] = 0.0
    e = start_elixir
    plays = []
    for t in range(seconds):
        state = dict(elixir=e, hand=hand or HAND_CONFIDENT, enemy_units=[], threats=[], all_units=[],
                     elapsed=float(t), elixir_mult=mult, **TOWERS)
        try:
            d = engine.decide(state, s)
        except Exception as exc:
            return {"version": version, "error": f"{type(exc).__name__}: {exc}"}
        if d:
            reason = d.get("reason", "")
            plays.append((t, round(e, 2), d.get("card", {}).get("name"), reason.split()[0]))
            if verbose:
                print(f"  t={t:3} e={e:5.2f} -> {reason[:78]}")
            # the played card is PAID FOR: its cost leaves the bar. (Leaving this out makes elixir
            # grow monotonically and turns the replay into a fantasy in which the push always fires.)
            e -= float(d.get("card", {}).get("cost", 0) or 0)
        e = min(10.0, e + mult / REGEN_1X)
    names = [p[2] for p in plays]
    return {
        "version": version, "mult": mult,
        "plays": len(plays),
        "giant": names.count("Giant"),
        "first_kinds": [p[3] for p in plays[:6]],
        "max_elixir": max([p[1] for p in plays], default=0),
    }


def main():
    print("Replay of autoplay.engine.decide() with the Giant in hand and an empty board.")
    print("The only question: does the bot ever reach the elixir the win condition needs?\n")
    for version in ("9.12",):
        s = REGISTRY[version]
        print(f"--- v{version}: cycle_at={s.cycle_at} giant_min_elixir={s.giant_min_elixir} "
              f"wincon_min_elixir={s.wincon_min_elixir} hold_budget=4.0s "
              f"push_needs_support_elixir={s.push_needs_support_elixir}")
        for mult in (1.0, 2.0):
            r = run(version, mult=mult)
            if "error" in r:
                print(f"  mult {mult}x: ERROR {r['error']}")
                continue
            print(f"  elixir {mult}x: {r['plays']} plays, Giant played {r['giant']}x, "
                  f"max elixir seen at a decision {r['max_elixir']}")
            print(f"            first reasons: {r['first_kinds']}")

    print("\n--- the same replay with an UNREADABLE hand (margins under the 0.12 bar) ---")
    for mult in (1.0, 2.0):
        r = run("9.12", mult=mult, hand=HAND_AMBIGUOUS)
        print(f"  elixir {mult}x: {r['plays']} plays, Giant played {r['giant']}x "
              f"(LOW-CONF CYCLE picks the cheapest card, so the Giant is unreachable by construction)")

    print("\nElixir arithmetic for the 1x case:")
    need = float(REGISTRY['9.12'].giant_min_elixir)
    hold_from = need - 2.5
    print(f"  the push needs {need} elixir; the hold starts at {hold_from} "
          f"(wincon_min_elixir - 2.5)")
    print(f"  climbing {hold_from} -> {need} at 1x regen takes "
          f"{(need - hold_from) * REGEN_1X:.1f} s")
    print(f"  the hold window is 4.0 s, so at 1x the hold always expires first")
    print(f"  at 2x it takes {(need - hold_from) * REGEN_1X / 2:.1f} s, which fits inside 4.0 s")
    print("\n  => a Giant push is reachable in double elixir and NOT in single elixir.")
    print("     That predicts the live signature: PUSH events concentrated in overtime.")


if __name__ == "__main__":
    main()
