"""Experiment 4: the repo's REAL rule cascade, ported to the simulator, then three fixes A/B'd.

Arms (200 paired matches each vs the fixed reference):
  R0  repo-mirror        : the 5-rule cascade from autoplay/engine.py, thresholds from v5.0.0
  R1  push-gate relaxed  : Giant allowed when no enemy troop is in OUR half (not "zero enemy units")
  R2  elixir hold        : with Giant in hand, never cycle below 7 elixir; push at 9.5
  R3  defence behind     : defender placed behind the threat, distance scaled by threat HP
  R4  all three fixes
  R5  cycle only         : the control that beat everything last time
"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(__file__))
import runner as R
import sim as S
import strategies as ST

# v5.0.0 thresholds, in the repo's own units where possible
TH = dict(giant_min_elixir=7.0, cycle_at=9.5, elixir_reserve=2.0,
          arrows_min_targets=3, fireball_min_targets=2, fireball_min_elixir=7.5,
          cluster_px=130, tank_hp=2000, intercept_dy=-35)


def troops(v, side):
    return [u for u in v.units if u["team"] == side and u["kind"] == "TROOP"]


def in_our_half(v, u):
    return (u["ty"] < 16) if v.team == 0 else (u["ty"] > 16)


def repo_policy(fix_gate=False, fix_hold=False, fix_defence=False, name="R0"):
    stats = {}

    def log(k):
        stats[k] = stats.get(k, 0) + 1

    def p(team, st, v, rng):
        e = v.me["elixir"]
        hand = [h["name"] for h in v.me["hand"]]
        mine, foes = troops(v, team), troops(v, 1 - team)

        # 1. spells on clusters (repo skips clusters on the enemy side)
        for s, need in (("Arrows", TH["arrows_min_targets"]), ("Fireball", TH["fireball_min_targets"])):
            if s not in hand or e + 1e-9 < S.card_info(s)["elixir"]:
                continue
            if s == "Fireball" and e < TH["fireball_min_elixir"]:
                continue
            cluster = [f for f in foes if in_our_half(v, f)]
            if len(cluster) >= need:
                cx = sum(f["tx"] for f in cluster) / len(cluster)
                cy = sum(f["ty"] for f in cluster) / len(cluster)
                log(f"spell:{s}")
                return (s, cx, cy)

        # 2. defence
        threats = [f for f in foes if in_our_half(v, f)]
        if threats:
            t = max(threats, key=lambda u: u["hp"])
            tanky = t["max_hp"] >= TH["tank_hp"]
            order = (["MiniPekka", "Valkyrie"] if tanky else []) + ["Knight", "Firecracker", "Minions"]
            pick = next((c for c in order if c in hand and e + 1e-9 >= S.card_info(c)["elixir"]), None)
            if pick:
                if fix_defence:
                    # behind the threat, distance scaled by how tanky it is (1.0-2.0 tiles)
                    depth = 1.0 + min(1.0, t["max_hp"] / 4000.0)
                    ty = t["ty"] + (depth if team == 0 else -depth)
                else:
                    ty = t["ty"] + (TH["intercept_dy"] / 45.0)   # -35 px ~ -0.8 tiles
                ty = max(2.0, min(14.0, ty)) if team == 0 else max(20.0, min(29.0, ty))
                log(f"defend:{pick}")
                return (pick, t["tx"], ty)

        # 3. counterpush behind an advancing unit
        lead = [u for u in mine if (u["ty"] > 16 if team == 0 else u["ty"] < 16)]
        if lead and e >= 4.0:
            for c in ("Firecracker", "Minions"):
                if c in hand and e + 1e-9 >= S.card_info(c)["elixir"]:
                    u = max(lead, key=lambda x: x["ty"] if team == 0 else -x["ty"])
                    log(f"counter:{c}")
                    return (c, u["tx"], u["ty"] + (-1.2 if team == 0 else 1.2))

        # 4. Giant push
        gate_ok = (not foes) if not fix_gate else (not [f for f in foes if in_our_half(v, f)])
        if "Giant" in hand and e + 1e-9 >= TH["giant_min_elixir"] and gate_ok:
            lane = ST.weakest_lane(v)
            log("push:giant")
            return ("Giant", 6.0 if lane == 0 else 12.0, 4.5 if team == 0 else 27.5)

        # 5. cycle (or hold for the win condition)
        cheap = sorted([h for h in v.me["hand"] if h["kind"] == "TROOP"], key=lambda h: h["cost"])
        if cheap:
            h = cheap[0]
            if e + 1e-9 >= h["cost"]:
                hold = fix_hold and "Giant" in hand
                if hold:
                    if e >= 9.5:
                        lane = ST.weakest_lane(v)
                        log("push:giant:hold-release")
                        return ("Giant", 6.0 if lane == 0 else 12.0, 4.5 if team == 0 else 27.5)
                    if e - h["cost"] < 7.0:
                        log("hold")
                        return None
                if e >= TH["cycle_at"] or not hold:
                    log(f"cycle:{h['name']}")
                    return (h["name"], 5.6, 10.5 if team == 0 else 21.5)
        log("idle")
        return None

    p.stats = stats
    p.name = name
    return p


def main():
    n = int(os.environ.get("N_MATCHES", "200"))
    arms = [
        ("R0 repo-mirror", repo_policy()),
        ("R1 push-gate", repo_policy(fix_gate=True)),
        ("R2 elixir-hold", repo_policy(fix_hold=True)),
        ("R3 defence-behind", repo_policy(fix_defence=True)),
        ("R4 all three", repo_policy(fix_gate=True, fix_hold=True, fix_defence=True)),
        ("R5 cycle only", ST.make_policy(allowed=ST.ALL, use_push=False, name="R5")),
        ("R6 supported push", ST.make_policy(allowed=ST.ALL,
                                             support=("Knight", "Firecracker", "MiniPekka"),
                                             defence=("Valkyrie", "MiniPekka"), name="R6")),
    ]
    REF = ST.reference()
    out = []
    print(f"{'arm':20} {'win%':>6} {'W/D/L':>10} {'cr+':>5} {'cr-':>5} {'dmg+':>7} {'dmg-':>7} {'Giant/m':>8}")
    print("-" * 78)
    for label, pol in arms:
        pol.stats.clear()
        r = ST_eval(pol, REF, n)
        cp = r["cards_played"].get("Giant", 0) / n
        print(f"{label:20} {r['win_rate']*100:6.1f} {r['wins']:3}/{r['draws']:2}/{r['losses']:3} "
              f"{r['crowns_for']:5.2f} {r['crowns_against']:5.2f} {r['tower_dealt']:7.0f} "
              f"{r['tower_lost']:7.0f} {cp:8.2f}")
        out.append((label, r, dict(pol.stats)))
    with open("exp4_repo_rules.json", "w") as f:
        json.dump(out, f, indent=1)


def ST_eval(policy, ref, n, seed0=11000, delay=0):
    """Paired, side-swapped evaluation against `ref`."""
    W = D = L = 0
    crf = cra = dealt = lost = 0
    played = {}
    for i in range(n):
        swap = (i % 2 == 1)
        a, b = (ref, policy) if swap else (policy, ref)
        m = R.play_match(a, b, seed=seed0 + i // 2, rng_seed=seed0 + i, command_delay_ticks=delay)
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
