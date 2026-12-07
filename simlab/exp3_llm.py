"""Experiment 3: LLM-as-policy pilot (local ollama model), vs the fixed rule reference.

Small N on purpose: each decision costs a model call (~2.4 s warm on this Mac). This measures
whether a language model can drive the game at all, and what it costs, before any tuning.
"""
import sys, os, json, time, statistics
sys.path.insert(0, os.path.dirname(__file__))
import runner as R
import strategies as ST
import llm_policy as L

N = int(os.environ.get("N_MATCHES", "5"))
MODEL = os.environ.get("MODEL", "qwen3.5:9b")
PROVIDER = os.environ.get("PROVIDER", "ollama")
BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:9000/v1")
REF = ST.reference()


def main():
    pol = L.make_llm_policy(MODEL, provider=PROVIDER, base_url=BASE_URL, api_key="x",
                            timeout=120, fallback=REF)
    W = D = Ls = 0
    crf = cra = 0
    dealt = lost = 0
    t0 = time.time()
    for i in range(N):
        swap = (i % 2 == 1)
        a, b = (REF, pol) if swap else (pol, REF)
        m = R.play_match(a, b, seed=9000 + i // 2, rng_seed=9000 + i)
        mine = 1 if swap else 0
        w = m["winner"]
        if w == mine:
            W += 1
        elif w in (-1, None):
            D += 1
        else:
            Ls += 1
        crf += m["crowns"][mine]
        cra += m["crowns"][1 - mine]
        dealt += sum(m["tower_dealt"]) if mine == 0 else sum(m["tower_lost"])
        lost += sum(m["tower_lost"]) if mine == 0 else sum(m["tower_dealt"])
        print(f"  match {i}: winner={w} mine={mine} crowns={m['crowns']} "
              f"t={time.time()-t0:.0f}s calls={pol.stats['calls']} fallback={pol.stats['fallback']}")
    lat = pol.stats["latency"] or [0]
    print(f"skipped (elixir gate): {pol.stats.get('skipped',0)}")
    out = dict(model=MODEL, n=N, wins=W, draws=D, losses=Ls, win_rate=W / N,
               crowns_for=crf / N, crowns_against=cra / N,
               tower_dealt=dealt / N, tower_lost=lost / N,
               calls=pol.stats["calls"], ok=pol.stats["ok"], bad_json=pol.stats["bad_json"],
               fallback=pol.stats["fallback"],
               lat_median=statistics.median(lat), lat_mean=sum(lat) / len(lat), lat_max=max(lat),
               wall_s=time.time() - t0)
    print(json.dumps(out, indent=1))
    with open(f"exp3_llm_{MODEL.replace(':','_')}.json", "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
