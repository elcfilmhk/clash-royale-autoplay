"""EXPERIMENT 6 — is "pick behaviour from the opponent's deck" worth anything?

Why a new opponent model
------------------------
`replay_opponents.py` cannot react, and `archetypes.py` spreads only 74-82% across opponent decks, so
neither can test adaptation. `opponents.py` supplies five *reactive* archetypes with their own decks and
their own win conditions. This experiment measures, per archetype, paired and with the sides swapped:

  cycle-only     the strongest fixed policy this simulator has measured (base = control)
  v7.3           the policy the bot actually ships (context: does the live policy differ per archetype?)
  adaptive       cycle-only + one archetype-conditioned switch, triggered by cards the opponent reveals
  oracle         the same code told the true archetype at tick 0 (upper bound for the switches alone)

Read the result as:
  * oracle - cycle-only  = the value of the switches, with a perfect deck read
  * adaptive - oracle    = what online identification costs
  * adaptive - cycle-only = what a real adaptive bot would bank

    python exp6_adapt.py                 # N=120 per archetype per arm
    N=40 ARCH=air python exp6_adapt.py   # one archetype, quick
"""
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
import adaptive as AD
import live_policies as LP
import opponents as OPP
import runner as R

OURS = LP.OUR_DECK
DELAY = int(os.environ.get("DELAY", "30"))
HERE = os.path.dirname(os.path.abspath(__file__))


def wilson(w, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = w / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)


def run_arm(pol, arch, n, seed0):
    """Paired, sides swapped. Seeds are shared across arms (same seed0, same i)."""
    deck = OPP.ARCHETYPES[arch]["deck"]
    W = D = L = dealt = lost = 0
    tag_hits = tag_total = 0
    for i in range(n):
        swap = i % 2 == 1
        opp = OPP.make_archetype(arch)
        if swap:
            a, b, deck_a, deck_b, mine = opp, pol, deck, OURS, 1
        else:
            a, b, deck_a, deck_b, mine = pol, opp, OURS, deck, 0
        m = R.play_match(a, b, seed=seed0 + i // 2, deck_a=deck_a, deck_b=deck_b,
                         command_delay_ticks=DELAY)
        w = m["winner"]
        if w == mine:
            W += 1
        elif w in (-1, None):
            D += 1
        else:
            L += 1
        dealt += sum(m["tower_dealt"]) if mine == 0 else sum(m["tower_lost"])
        lost += sum(m["tower_lost"]) if mine == 0 else sum(m["tower_dealt"])
        read = getattr(pol, "read", None)
        if read is not None:
            tags = [t for _, t, _ in read.log]
            if tags:
                tag_total += 1
                if tags[-1] == arch:
                    tag_hits += 1
    lo, hi = wilson(W, n)
    return dict(n=n, wins=W, draws=D, losses=L, win=W / n, ci=(lo, hi),
                dealt=dealt / n, lost=lost / n,
                tag_coverage=tag_total / n if tag_total else 0.0,
                tag_acc=tag_hits / tag_total if tag_total else None)


def arms_for(arch):
    return [
        ("cycle-only", LP.cycle_only()),
        ("v7.3", LP.v73_giant_first()),
        ("adaptive", AD.make_adaptive(name="adaptive")),
        ("oracle", AD.make_adaptive(oracle_tag=arch, name=f"oracle:{arch}")),
    ]


def main():
    n = int(os.environ.get("N_MATCHES", "120"))
    only = os.environ.get("ARCH")
    arches = [only] if only else list(OPP.ARCHETYPES)
    seed0 = int(os.environ.get("SEED0", "71000"))
    out = {}
    print(f"experiment 6: {n} paired matches per arm per archetype, delay {DELAY} ticks, "
          f"deck {OURS}\n")
    hdr = (f"{'archetype':10} {'arm':10} {'win%':>6} {'95% CI':>13} {'W/D/L':>10} "
           f"{'dmg+':>6} {'dmg-':>6} {'read':>9} {'acc':>5}")
    print(hdr)
    print("-" * len(hdr))
    for arch in arches:
        rows = {}
        t0 = time.time()
        for label, pol in arms_for(arch):
            r = run_arm(pol, arch, n, seed0)
            r["stats"] = dict(sorted(getattr(pol, "stats", {}).items(), key=lambda kv: -kv[1])[:10])
            rows[label] = r
            acc = "-" if r["tag_acc"] is None else f"{100*r['tag_acc']:.0f}%"
            print(f"{arch:10} {label:10} {100*r['win']:6.1f} "
                  f"{100*r['ci'][0]:5.1f}-{100*r['ci'][1]:5.1f} "
                  f"{r['wins']:3}/{r['draws']:2}/{r['losses']:3} {r['dealt']:6.0f} {r['lost']:6.0f} "
                  f"{100*r['tag_coverage']:8.0f}% {acc:>5}")
        out[arch] = rows
        print(f"{'':10} ({time.time()-t0:.0f}s) adaptive counters: "
              f"{ {k: v for k, v in rows['adaptive']['stats'].items() if k.startswith('adapt') or k.startswith('tag')} }\n")
    path = os.path.join(HERE, "adapt_results.json")
    json.dump(dict(n=n, delay=DELAY, seed0=seed0, results=out), open(path, "w"), indent=1)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
