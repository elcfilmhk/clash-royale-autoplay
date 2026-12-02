"""Experiment 2: rule teacher vs distilled student vs LLM policy, same opponent, same seeds.

Metric: win rate vs the fixed reference, crowns, tower damage, and wall-clock per decision.
The reference is the rule policy itself, so teacher-vs-reference should land near 50% (a sanity
check that the harness is neutral); the student should be close to the teacher at ~1000x the speed.
"""
import sys, os, json, time, pickle, random
sys.path.insert(0, os.path.dirname(__file__))
import runner as R
import strategies as ST

N = int(os.environ.get("N_MATCHES", "100"))
REF = ST.reference()


def evaluate(policy, n=N, seed0=7000, label=""):
    W = D = L = 0
    crf = cra = 0
    dealt = lost = 0
    t0 = time.time()
    decisions = 0
    for i in range(n):
        swap = (i % 2 == 1)
        a, b = (REF, policy) if swap else (policy, REF)
        m = R.play_match(a, b, seed=seed0 + i // 2, rng_seed=seed0 + i)
        mine = 1 if swap else 0
        w = m["winner"]
        if w == mine:
            W += 1
        elif w in (-1, None):
            D += 1
        else:
            L += 1
        crf += m["crowns"][mine]
        cra += m["crowns"][1 - mine]
        dealt += sum(m["tower_dealt"]) if mine == 0 else sum(m["tower_lost"])
        lost += sum(m["tower_lost"]) if mine == 0 else sum(m["tower_dealt"])
        decisions += sum(1 for e in m["events"] if e["team"] == mine)
    dt = time.time() - t0
    return dict(label=label, n=n, wins=W, draws=D, losses=L, win_rate=W / n,
                crowns_for=crf / n, crowns_against=cra / n,
                tower_dealt=dealt / n, tower_lost=lost / n,
                secs=dt, ms_per_match=dt / n * 1000, ms_per_decision=dt / max(decisions, 1) * 1000)


def main():
    rows = []
    teacher = REF
    rows.append(evaluate(teacher, label="teacher (rules)"))

    if os.path.exists("student.pkl"):
        import distill
        with open("student.pkl", "rb") as f:
            _, cm, kmodel, cells = pickle.load(f)
        student = distill.Student(cm, kmodel, cells)
        rows.append(evaluate(student, label="student (tree)"))
    print(f"\n{'policy':22} {'win%':>6} {'W/D/L':>10} {'cr+':>5} {'cr-':>5} {'dmg+':>7} {'dmg-':>7} {'ms/dec':>8} {'ms/match':>9}")
    print("-" * 92)
    for r in rows:
        print(f"{r['label']:22} {r['win_rate']*100:6.1f} {r['wins']:3}/{r['draws']:2}/{r['losses']:3} "
              f"{r['crowns_for']:5.2f} {r['crowns_against']:5.2f} {r['tower_dealt']:7.0f} {r['tower_lost']:7.0f} "
              f"{r['ms_per_decision']:8.3f} {r['ms_per_match']:9.0f}")
    with open("exp2_compare.json", "w") as f:
        json.dump(rows, f, indent=1)


if __name__ == "__main__":
    main()
