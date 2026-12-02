"""Which opponent decks beat us? Win rate by archetype, measured on the replay corpus.

The user's point: the strategy may need to change for the opponent's strategy, their card combo, and their
levels. This answers the first half with data instead of opinion — take the 200+ real battles we can drive
in the simulator, tag each opponent deck by the threats it actually carries, and see where a candidate
policy collapses.

    python archetypes.py                 # cycle-only, 120 opponents
    POLICY=v5 N_MATCHES=200 python archetypes.py
"""
import os
import sys
import time
from collections import defaultdict

sys.path.insert(0, os.path.dirname(__file__))
import replay_opponents as RO
import strategies as ST
import leaderboard as LB

TAGS = {
    "air": {"Minions", "MinionHorde", "Bats", "BabyDragon", "InfernoDragon", "ElectroDragon",
            "Balloon", "LavaHound", "MegaMinion", "FlyingMachine", "SkeletonDragons", "Phoenix"},
    "swarm": {"SkeletonArmy", "GoblinGang", "MinionHorde", "Barbarians", "Guards", "Bats",
              "SpearGoblins", "SkeletonDragons"},
    "building": {"Cannon", "Tesla", "InfernoTower", "GoblinHut", "BarbarianHut", "Tombstone",
                 "XBow", "Mortar", "Furnace", "ElixirCollector"},
    "beatdown": {"Golem", "LavaHound", "ElectroGiant", "Giant", "RoyalGiant", "Pekka",
                 "GoblinGiant", "ElixirGolem"},
    "cycle": {"HogRider", "Miner", "GoblinBarrel", "SkeletonBarrel", "WallBreakers", "RamRider"},
    "spellbait": {"GoblinBarrel", "Princess", "GoblinGang", "SkeletonArmy", "DartGoblin",
                  "Firecracker", "SpearGoblins"},
}


def tags_for(deck):
    out = [name for name, cards in TAGS.items() if set(deck) & cards]
    return out or ["other"]


def policy_from_env():
    which = os.environ.get("POLICY", "cycle")
    if which == "cycle":
        return ST.make_policy(allowed=ST.ALL, use_push=False, name="cycle")
    if which == "v5":
        return ST.reference()
    if which == "v6":
        return LB.v6_cycle_control()
    if which == "search":
        import search_policy
        return search_policy.make_search_policy()
    raise SystemExit(f"unknown POLICY={which}")


def main():
    n = int(os.environ.get("N_MATCHES", "120"))
    reps = RO.load_replays(limit=n)
    pol = policy_from_env()
    print(f"policy: {pol.name} | opponents: {len(reps)} real decks\n")
    bucket = defaultdict(lambda: [0, 0, 0, 0])       # wins, games, dealt, lost
    t0 = time.time()
    for i, rep in enumerate(reps):
        m = RO.play(pol, rep, seed=i)
        w = m["winner"]
        dealt = sum(m["tower_dealt"])
        lost = sum(m["tower_lost"])
        for tag in tags_for(rep["deck"]):
            b = bucket[tag]
            b[0] += 1 if w == 0 else 0
            b[1] += 1
            b[2] += dealt
            b[3] += lost
    print(f"{'archetype':12} {'win%':>6} {'games':>6} {'dmg+':>7} {'dmg-':>7}  sample decks")
    print("-" * 74)
    for tag, (w, g, d, l) in sorted(bucket.items(), key=lambda kv: kv[1][0] / max(kv[1][1], 1)):
        sample = next((",".join(r["deck"][:4]) for r in reps if tag in tags_for(r["deck"])), "")
        print(f"{tag:12} {100*w/max(g,1):6.1f} {g:6} {d/max(g,1):7.0f} {l/max(g,1):7.0f}  {sample}")
    print(f"\n{time.time()-t0:.0f}s for {len(reps)} matches")


if __name__ == "__main__":
    main()
