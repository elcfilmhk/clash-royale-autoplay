"""Leaderboard: every candidate policy vs one fixed reference, paired, with a confidence interval.

This is the "regular review" tool. Run it after any strategy change; the numbers go into
`leaderboard.json`, and every run appends a line to `leaderboard-history.jsonl` so win-rate movement can
be reviewed over time (cron-friendly: no arguments, no device, exit code 0 on success).

    python leaderboard.py                 # N=200 per arm, 1.5 s command delay
    N_MATCHES=100 DELAY=0 python leaderboard.py

Metres: win rate vs the reference, crowns for/against, tower damage dealt/taken, and how often the
candidate actually played its win condition. A candidate is only interesting if its 95% interval is
above the previous version's point estimate.
"""
import json
import math
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
import runner as R
import sim as S
import strategies as ST
import exp4_repo_rules as REPO

N = int(os.environ.get("N_MATCHES", "200"))
DELAY = int(os.environ.get("DELAY", "30"))     # ticks; 30 = 1.5 s, the real command delay
REF = ST.reference()
HERE = os.path.dirname(os.path.abspath(__file__))


def v6_cycle_control():
    """v6.0.0 cycle-control, expressed in the simulator.

    Semantics mirror strategies/v6.0.0.json: cycle the cheapest card at the back, answer threats with a
    layered defence, cast spells on THEIR side when enough units cluster, and send the Giant only when
    already ahead (here: an enemy princess tower is meaningfully damaged).
    """
    stats = {}

    def log(k):
        stats[k] = stats.get(k, 0) + 1

    def p(team, st, v, rng):
        e = v.me["elixir"]
        hand = [h["name"] for h in v.me["hand"]]
        mine = [u for u in v.units if u["team"] == team and u["kind"] == "TROOP"]
        foes = [u for u in v.units if u["team"] != team and u["kind"] == "TROOP"]
        their_towers = [u for u in v.foe_towers if u["tower_slot"] in (1, 2)]
        ahead = bool(their_towers) and min(u["hp"] / max(u["max_hp"], 1) for u in their_towers) <= 0.75

        # 1. spells forward (the whole point of v6's spell change)
        for s, need in (("Fireball", 2), ("Arrows", 3)):
            if s in hand and e + 1e-9 >= S.card_info(s)["elixir"] and len(foes) >= need:
                cx = sum(f["tx"] for f in foes) / len(foes)
                cy = sum(f["ty"] for f in foes) / len(foes)
                log(f"spell:{s}")
                return (s, cx, cy)

        # 2. layered defence: first card in front of the deepest threat, a second if the threat is big
        threats = [f for f in foes if (f["ty"] < 16 if team == 0 else f["ty"] > 16)]
        if threats:
            t = max(threats, key=lambda u: u["hp"])
            order = ["MiniPekka", "Valkyrie", "Knight", "Firecracker", "Minions"]
            pick = next((c for c in order if c in hand
                         and e + 1e-9 >= S.card_info(c)["elixir"]), None)
            if pick:
                ty = t["ty"] + (1.1 if team == 0 else -1.1)
                ty = max(4.2, min(15.0, ty)) if team == 0 else max(17.0, min(27.8, ty))
                log(f"defend:{pick}")
                return (pick, t["tx"], ty)

        # 3. counterpush off a surviving defender
        lead = [u for u in mine if (u["ty"] > 16 if team == 0 else u["ty"] < 16)]
        if lead and e >= 4.0:
            for c in ("Firecracker", "Minions"):
                if c in hand and e + 1e-9 >= S.card_info(c)["elixir"]:
                    u = max(lead, key=lambda x: x["ty"] if team == 0 else -x["ty"])
                    log(f"counter:{c}")
                    return (c, u["tx"], u["ty"] + (-1.2 if team == 0 else 1.2))

        # 4. the Giant, only when already ahead
        if ahead and "Giant" in hand and e >= 8.6:
            lane = ST.weakest_lane(v)
            log("push:giant:ahead")
            return ("Giant", 6.5 if lane == 0 else 11.5, 4.5 if team == 0 else 27.5)

        # 5. cycle
        cheap = sorted([h for h in v.me["hand"] if h["kind"] == "TROOP"], key=lambda h: h["cost"])
        if cheap and e + 1e-9 >= cheap[0]["cost"]:
            c = cheap[0]
            log(f"cycle:{c['name']}")
            return (c["name"], 6.0 if rng.random() < 0.5 else 12.0, 5.0 if team == 0 else 27.0)
        log("idle")
        return None

    p.stats = stats
    p.name = "v6 cycle-control"
    return p


def cycle_control(push_gate="ahead", bridge_pressure=False, name="cycle-control"):
    """The v6.x family in one place.

    push_gate: "ahead" (v6: only when a tower is damaged) | "half_clear" (v6.1: when nothing threatens us)
               | "never"
    bridge_pressure: v6.2 — with elixir >= 9 and nothing threatening, spend the surplus at a bridge
               instead of cycling into the back row.
    """
    stats = {}

    def log(k):
        stats[k] = stats.get(k, 0) + 1

    def p(team, st, v, rng):
        e = v.me["elixir"]
        hand = [h["name"] for h in v.me["hand"]]
        mine = [u for u in v.units if u["team"] == team and u["kind"] == "TROOP"]
        foes = [u for u in v.units if u["team"] != team and u["kind"] == "TROOP"]
        threats = [f for f in foes if (f["ty"] < 16 if team == 0 else f["ty"] > 16)]
        their_towers = [u for u in v.foe_towers if u["tower_slot"] in (1, 2)]
        ahead = bool(their_towers) and min(u["hp"] / max(u["max_hp"], 1) for u in their_towers) <= 0.75

        for s_, need in (("Fireball", 2), ("Arrows", 3)):
            if s_ in hand and e + 1e-9 >= S.card_info(s_)["elixir"] and len(foes) >= need:
                cx = sum(f["tx"] for f in foes) / len(foes)
                cy = sum(f["ty"] for f in foes) / len(foes)
                log(f"spell:{s_}")
                return (s_, cx, cy)

        if threats:
            t = max(threats, key=lambda u: u["hp"])
            order = ["MiniPekka", "Valkyrie", "Knight", "Firecracker", "Minions"]
            pick = next((c for c in order if c in hand
                         and e + 1e-9 >= S.card_info(c)["elixir"]), None)
            if pick:
                ty = t["ty"] + (1.1 if team == 0 else -1.1)
                ty = max(4.2, min(15.0, ty)) if team == 0 else max(17.0, min(27.8, ty))
                log(f"defend:{pick}")
                return (pick, t["tx"], ty)

        lead = [u for u in mine if (u["ty"] > 16 if team == 0 else u["ty"] < 16)]
        if lead and e >= 4.0:
            for c in ("Firecracker", "Minions"):
                if c in hand and e + 1e-9 >= S.card_info(c)["elixir"]:
                    u = max(lead, key=lambda x: x["ty"] if team == 0 else -x["ty"])
                    log(f"counter:{c}")
                    return (c, u["tx"], u["ty"] + (-1.2 if team == 0 else 1.2))

        gate = (ahead if push_gate == "ahead"
                else (not threats) if push_gate == "half_clear"
                else False)
        if "Giant" in hand and e >= (8.6 if push_gate == "half_clear" else 8.6) and gate:
            lane = ST.weakest_lane(v)
            log("push:giant")
            return ("Giant", 6.5 if lane == 0 else 11.5, 4.5 if team == 0 else 27.5)

        if bridge_pressure and e >= 9.0 and not threats:
            cheap = sorted([h for h in v.me["hand"] if h["kind"] == "TROOP"], key=lambda h: h["cost"])
            if cheap and e + 1e-9 >= cheap[0]["cost"]:
                lane = ST.weakest_lane(v)
                log(f"pressure:{cheap[0]['name']}")
                return (cheap[0]["name"], 6.5 if lane == 0 else 11.5, 15.0 if team == 0 else 17.0)

        cheap = sorted([h for h in v.me["hand"] if h["kind"] == "TROOP"], key=lambda h: h["cost"])
        if cheap and e + 1e-9 >= cheap[0]["cost"]:
            c = cheap[0]
            log(f"cycle:{c['name']}")
            return (c["name"], 6.0 if rng.random() < 0.5 else 12.0, 5.0 if team == 0 else 27.0)
        log("idle")
        return None

    p.stats = stats
    p.name = name
    return p


def v61_gate_half_clear():
    return cycle_control(push_gate="half_clear", name="v6.1 gate-half-clear")


def v62_pressure():
    return cycle_control(push_gate="half_clear", bridge_pressure=True, name="v6.2 pressure")


def wilson(w, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = w / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)


def evaluate(policy, n, seed0=31000):
    W = D = L = 0
    crf = cra = dealt = lost = 0
    played = {}
    t0 = time.time()
    for i in range(n):
        swap = i % 2 == 1
        a, b = (REF, policy) if swap else (policy, REF)
        m = R.play_match(a, b, seed=seed0 + i // 2, rng_seed=seed0 + i, command_delay_ticks=DELAY)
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
    lo, hi = wilson(W, n)
    return dict(n=n, wins=W, draws=D, losses=L, win_rate=W / n, ci_lo=lo, ci_hi=hi,
                crowns_for=crf / n, crowns_against=cra / n,
                tower_dealt=dealt / n, tower_lost=lost / n,
                giant_per_match=played.get("Giant", 0) / n,
                cards=played, secs=time.time() - t0)


def main():
    arms = [
        ("repo v5.0.0 (shipped rules)", REPO.repo_policy()),
        ("v6.0.0 cycle-control", v6_cycle_control()),
        ("cycle only (control)", ST.make_policy(allowed=ST.ALL, use_push=False, name="cycle")),
    ]
    rows = []
    print(f"leaderboard: N={N} per arm, command delay {DELAY} ticks ({DELAY/20:.1f} s), vs one fixed reference\n")
    hdr = f"{'arm':30} {'win%':>6} {'95% CI':>14} {'W/D/L':>11} {'cr+':>5} {'cr-':>5} {'dmg+':>6} {'dmg-':>6} {'Giant/m':>8}"
    print(hdr)
    print("-" * len(hdr))
    for label, pol in arms:
        pol.stats.clear()
        r = evaluate(pol, N)
        r["arm"] = label
        r["stats"] = dict(pol.stats)
        rows.append(r)
        print(f"{label:30} {r['win_rate']*100:6.1f} {r['ci_lo']*100:6.1f}-{r['ci_hi']*100:5.1f} "
              f"{r['wins']:3}/{r['draws']:2}/{r['losses']:3} {r['crowns_for']:5.2f} {r['crowns_against']:5.2f} "
              f"{r['tower_dealt']:6.0f} {r['tower_lost']:6.0f} {r['giant_per_match']:8.2f}")

    try:
        sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=HERE,
                                      text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        sha = "unknown"
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S")
    out = dict(timestamp=stamp, git=sha, n=N, delay_ticks=DELAY, arms=rows)
    with open(os.path.join(HERE, "leaderboard.json"), "w") as f:
        json.dump(out, f, indent=1)
    if N >= 100:
        with open(os.path.join(HERE, "leaderboard-history.jsonl"), "a") as f:
            f.write(json.dumps(dict(timestamp=stamp, git=sha, n=N, delay=DELAY,
                                    arms={r["arm"]: round(r["win_rate"], 4) for r in rows})) + "\n")
    else:
        print(f"note: N={N} < 100, so this run is NOT recorded in leaderboard-history.jsonl "
              f"(small-N runs are for smoke tests, not for trend review)")
    print(f"\nwrote leaderboard.json and appended leaderboard-history.jsonl (git {sha})")


if __name__ == "__main__":
    main()
