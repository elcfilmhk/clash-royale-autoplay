"""Experiment 1: card-by-card strategy ladder, measured in the simulator.

Each strategy plays N matches against a FIXED reference opponent (S1 +Giant), half of them with the
sides swapped so lane/side bias cancels. Every step must actually play the card it adds — that is
asserted, not assumed (v2 silently produced 9 identical rows because no step ever played its card).
"""
import sys, os, time, json
sys.path.insert(0, os.path.dirname(__file__))
import runner as R
import strategies as ST

N = int(os.environ.get("N_MATCHES", "200"))
REFERENCE = ST.reference()


def evaluate(policy, n=N, seed0=1000):
    wins = draws = losses = 0
    crowns_for = crowns_against = 0
    dealt = lost = 0
    played = {}
    t0 = time.time()
    for i in range(n):
        swap = (i % 2 == 1)
        a, b = (REFERENCE, policy) if swap else (policy, REFERENCE)
        m = R.play_match(a, b, seed=seed0 + i // 2, rng_seed=seed0 + i)
        w = m["winner"]
        mine = 1 if swap else 0
        if w == mine:
            wins += 1
        elif w == -1 or w is None:
            draws += 1
        else:
            losses += 1
        crowns_for += m["crowns"][mine]
        crowns_against += m["crowns"][1 - mine]
        dealt += sum(m["tower_dealt"]) if mine == 0 else sum(m["tower_lost"])
        lost += sum(m["tower_lost"]) if mine == 0 else sum(m["tower_dealt"])
        for e in m["events"]:
            if e["team"] == mine:
                played[e["card"]] = played.get(e["card"], 0) + 1
    return dict(n=n, wins=wins, draws=draws, losses=losses,
                win_rate=wins / n, crowns_for=crowns_for / n, crowns_against=crowns_against / n,
                tower_dealt=dealt / n, tower_lost=lost / n,
                secs=time.time() - t0, cards_played=played)


def main():
    rows = []
    print(f"reference = fully-unlocked same-family policy (fixed, both sides). N={N} matches per strategy.\n")
    hdr = (f"{'strategy':16} {'win%':>6} {'W/D/L':>10} {'cr+':>5} {'cr-':>5} "
           f"{'dmg+':>7} {'dmg-':>7} {'plays/m':>8} {'Giant':>6} {'Fb':>4} {'Arr':>4} {'s':>5}")
    print(hdr)
    print("-" * len(hdr))
    for name, pol in ST.ladder():
        pol.stats.clear()
        r = evaluate(pol)
        rows.append((name, r, dict(pol.stats)))
        cp = r["cards_played"]
        pm = sum(cp.values()) / r["n"]
        print(f"{name:16} {r['win_rate']*100:6.1f} {r['wins']:3}/{r['draws']:2}/{r['losses']:3} "
              f"{r['crowns_for']:5.2f} {r['crowns_against']:5.2f} {r['tower_dealt']:7.0f} "
              f"{r['tower_lost']:7.0f} {pm:8.2f} {cp.get('Giant',0)/r['n']:6.2f} "
              f"{cp.get('Fireball',0)/r['n']:4.2f} {cp.get('Arrows',0)/r['n']:4.2f} {r['secs']:5.1f}")
    with open("exp1_ladder.json", "w") as f:
        json.dump([(n, r, st) for n, r, st in rows], f, indent=1)
    print(f"\nthroughput: {N / rows[0][1]['secs']:.1f} matches/s (single core)")

    print("\nVALIDITY (a step is valid only if the card it adds is actually played):")
    for name, r, st in rows:
        cp = r["cards_played"]
        key = name.split("+")[-1].strip() if "+" in name else "cycle"
        used = cp.get(key, 0)
        flag = "ok" if (key == "cycle" or used > 0) else "INVALID: card never played"
        print(f"  {name:16} added={key:10} plays={used:5}  {flag}")


if __name__ == "__main__":
    main()
