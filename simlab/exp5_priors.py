"""Experiment 5: build a policy from the MEASURED replay priors (5,000 HF battles, 347k plays).

Measured priors (02-work/il_actions0.parquet, winners and losers pooled):
  giant        n=3163  median x=9, depth 14 (bridge-ish), 89% own half, 24% at the bridge
  fireball     n=6226  median depth 22 (their side)  -> offensive spell
  arrows       n=5622  median depth 21
  firecracker  n=1993  median depth 9  (back)
  musketeer    n=2945  median depth 7  (very back)
  mini-pekka   n=4784  win rate 45.6% when played -> the one card that correlates with LOSING
  tempo        first play median 10.8 s; 33 plays per match per side; lanes ~49% left / 37% right

This arm plays the priors literally: Giant at the bridge (not at the back), spells on their side,
cheap cycle at the back, mini-pekka only as a defender.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import runner as R
import sim as S
import strategies as ST

DEPTH_GIANT = 14.0       # measured median depth for Giant
DEPTH_CYCLE = 5.0        # back of our half
FIREBALL_MIN = 2
ARROWS_MIN = 3


def prior_policy(use_prior_giant=True, use_spells=True, drop_minipekka=False, name="P"):
    stats = {}

    def log(k):
        stats[k] = stats.get(k, 0) + 1

    def p(team, st, v, rng):
        e = v.me["elixir"]
        hand = [h["name"] for h in v.me["hand"]]
        mine = [u for u in v.units if u["team"] == team and u["kind"] == "TROOP"]
        foes = [u for u in v.units if u["team"] != team and u["kind"] == "TROOP"]
        to_y = (lambda d: d) if team == 0 else (lambda d: 32 - d)

        # 1. spell on their side of the river (measured: spells go deep)
        if use_spells:
            for s, need in (("Fireball", FIREBALL_MIN), ("Arrows", ARROWS_MIN)):
                if s in hand and e + 1e-9 >= S.card_info(s)["elixir"] and len(foes) >= need:
                    cx = sum(f["tx"] for f in foes) / len(foes)
                    cy = sum(f["ty"] for f in foes) / len(foes)
                    log(f"spell:{s}")
                    return (s, cx, cy)

        # 2. defend in our half (mini-pekka only here, never as a pusher)
        threats = [f for f in foes if (f["ty"] < 16 if team == 0 else f["ty"] > 16)]
        if threats:
            t = min(threats, key=lambda u: u["ty"] if team == 0 else -u["ty"])
            order = ["MiniPekka", "Valkyrie", "Knight", "Minions", "Firecracker"]
            pick = next((c for c in order if c in hand and e + 1e-9 >= S.card_info(c)["elixir"]), None)
            if pick:
                log(f"defend:{pick}")
                return (pick, t["tx"], t["ty"] + (0.9 if team == 0 else -0.9))

        # 3. the push: Giant at the measured depth, lane = weaker tower
        if "Giant" in hand and e + 1e-9 >= 8.6:
            lane = ST.weakest_lane(v)
            x = 6.5 if lane == 0 else 11.5
            y = to_y(DEPTH_GIANT)
            log("push:giant@bridge")
            return ("Giant", x, y)

        # 4. support the Giant we already have
        big = [u for u in mine if u["card"] == "Giant"]
        if big:
            for c in ("Firecracker", "Knight", "Valkyrie"):
                if c in hand and e + 1e-9 >= S.card_info(c)["elixir"]:
                    log(f"support:{c}")
                    return (c, big[0]["tx"], big[0]["ty"] + (1.2 if team == 0 else -1.2))

        # 5. hold elixir for the Giant (never spend below 8 while it is in hand), else cycle
        if "Giant" in hand:
            costs = [h["cost"] for h in v.me["hand"] if h["kind"] == "TROOP"]
            if costs and e - min(costs) < 8.0:
                log("hold")
                return None
        cheap = sorted([h for h in v.me["hand"] if h["kind"] == "TROOP"
                        and not (drop_minipekka and h["name"] == "MiniPekka")],
                       key=lambda h: h["cost"])
        if cheap and e + 1e-9 >= cheap[0]["cost"]:
            c = cheap[0]
            log(f"cycle:{c['name']}")
            return (c["name"], 6.0 if rng.random() < 0.5 else 12.0, to_y(DEPTH_CYCLE))
        log("idle")
        return None

    p.stats = stats
    p.name = name
    return p


def main():
    n = int(os.environ.get("N_MATCHES", "200"))
    REF = ST.reference()
    arms = [
        ("P1 priors", prior_policy()),
        ("P2 priors -minipekka", prior_policy(drop_minipekka=True)),
        ("P3 priors, Giant back", prior_policy(use_prior_giant=False)),
        ("R5 cycle only", ST.make_policy(allowed=ST.ALL, use_push=False, name="R5")),
    ]
    print(f"{'arm':24} {'win%':>6} {'W/D/L':>10} {'cr+':>5} {'cr-':>5} {'dmg+':>7} {'dmg-':>7} {'Giant/m':>8}")
    print("-" * 84)
    out = []
    for label, pol in arms:
        pol.stats.clear()
        r = ST_eval(pol, REF, n)
        print(f"{label:24} {r['win_rate']*100:6.1f} {r['wins']:3}/{r['draws']:2}/{r['losses']:3} "
              f"{r['crowns_for']:5.2f} {r['crowns_against']:5.2f} {r['tower_dealt']:7.0f} "
              f"{r['tower_lost']:7.0f} {r['cards_played'].get('Giant',0)/n:8.2f}")
        out.append((label, r, dict(pol.stats)))
    with open("exp5_priors.json", "w") as f:
        json.dump(out, f, indent=1)


def ST_eval(policy, ref, n, seed0=13000):
    W = D = L = 0
    crf = cra = dealt = lost = 0
    played = {}
    for i in range(n):
        swap = (i % 2 == 1)
        a, b = (ref, policy) if swap else (policy, ref)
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
        for ev in m["events"]:
            if ev["team"] == mine:
                played[ev["card"]] = played.get(ev["card"], 0) + 1
    return dict(n=n, wins=W, draws=D, losses=L, win_rate=W / n, crowns_for=crf / n,
                crowns_against=cra / n, tower_dealt=dealt / n, tower_lost=lost / n,
                cards_played=played)


if __name__ == "__main__":
    main()
