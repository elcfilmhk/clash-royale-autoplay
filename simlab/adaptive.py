"""Opponent-adaptive policy: read the opponent's deck from what they play, change ONE thing.

Design (and why it is built this way)
-------------------------------------
* Base = **cycle-only**, the strongest fixed policy this simulator has measured (v6.3 on the ladder,
  98.3% vs the self-written reference, 57-97% vs the new reactive archetypes). Adaptation is therefore
  measured against the best fixed behaviour, not against a weak one.
* The policy observes only what a player can observe: cards the opponent has *revealed* — units that
  have appeared on the board and spells they have cast. No access to their hand or deck list.
* A tag is only acted on once there is enough evidence (>= 3 distinct cards seen and >= 2 signals).
  Before that the policy is byte-for-byte the base policy, so any difference in the result is the
  adaptation firing, not a rewrite.
* `oracle=True` forces the true archetype from tick 0. Comparing adaptive vs oracle separates
  *identification error* from *policy value*: if oracle ~ adaptive, the identification is good enough;
  if oracle >> adaptive, the deck read is the bottleneck.

    python adaptive.py                  # identification accuracy only (no games)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import sim as S
from live_policies import CYCLE_Y, x_for, y_for
from opponents import in_own_half, depth, band_y

# --- what a revealed card tells you -----------------------------------------
# Cards in the archetype decks plus the near-miss cards a real deck would carry. A card can carry more
# than one tag on purpose: the ambiguity is what the identification has to resolve.
SIGNALS = {
    "air": {"Bats", "Minions", "MinionHorde", "MegaMinion", "BabyDragon", "LavaHound", "Balloon",
            "InfernoDragon", "Phoenix"},
    "beatdown": {"Golem", "LavaHound", "ElectroGiant", "Pekka", "RoyalGiant", "Giant", "GoblinGiant"},
    "cycle": {"HogRider", "Miner", "GoblinBarrel", "WallBreakers", "SkeletonBarrel", "RamRider"},
    "spellbait": {"GoblinBarrel", "GoblinGang", "SkeletonArmy", "Princess", "Bats", "DartGoblin",
                  "Firecracker"},
    "siege": {"Mortar", "XBow", "Tesla", "Cannon", "GoblinHut", "BarbarianHut", "InfernoTower",
              "Furnace"},
}

ANTI_AIR = {"Musketeer", "Archer", "Archers", "Minions"}
TANK_KILLER = "MiniPekka"
_KNOWN = {r[0] for r in S.catalogue()}


class DeckRead:
    """Online archetype inference from revealed cards."""

    def __init__(self):
        self.seen = []
        self.spells = []
        self.tag = None
        self.log = []          # (tick, tag, reason)

    def reset(self):
        self.__init__()

    def observe(self, tick, v):
        for u in v.foe_units:
            c = u.get("card")
            if c and c not in self.seen:
                self.seen.append(c)
        for s in v.state.get("spells", []):
            c = s.get("card")
            if c and s.get("team") != v.team and c not in self.spells:
                self.spells.append(c)

    def scores(self):
        """Cost-weighted: an 8-cost Golem says "beatdown" louder than three 2-3 cost flyers say "air".
        Without the weighting a Golem deck reads as "air" 3:1 and the policy answers the wrong threat."""
        rev = set(self.seen) | set(self.spells)
        out = {}
        for tag, cards in SIGNALS.items():
            out[tag] = sum(max(1, S.card_info(c)["elixir"] - 2) for c in (rev & cards) if c in _KNOWN)
        return out

    def update(self, tick):
        sc = self.scores()
        best = max(sc, key=lambda k: sc[k])
        total = sum(sc.values())
        evidence = len(set(self.seen) | set(self.spells))
        # require breadth of evidence, not one lucky signal
        if evidence >= 3 and sc[best] >= 2 and sc[best] >= 0.4 * max(total, 1):
            if self.tag != best:
                self.tag = best
                self.log.append((tick, best, dict(sc)))
        return self.tag


def _shape(score):
    return score


def make_adaptive(archetype=None, name=None, oracle_tag=None):
    """`oracle_tag` known => act on it from tick 0 (the upper bound for the same code)."""
    stats = {}
    read = DeckRead()

    def log(k):
        stats[k] = stats.get(k, 0) + 1

    last_tick = [-1]

    def p(team, st, v, rng):
        tick = st["tick"]
        if tick < last_tick[0]:          # new match: forget the previous opponent
            read.reset()
        last_tick[0] = tick
        read.observe(tick, v)
        tag = oracle_tag or read.update(tick)

        e = v.me["elixir"]
        hand = [h for h in v.me["hand"] if h["kind"] == "TROOP"]
        mine = [u for u in v.units if u["team"] == team and u["kind"] in ("TROOP", "BUILDING")]
        foes = [u for u in v.units if u["team"] != team and u["kind"] in ("TROOP", "BUILDING")]
        threats = [f for f in foes if in_own_half(team, f)]

        if tag:
            log(f"tag:{tag}")

        # ---- the adaptive switches ------------------------------------------
        # Every switch is a REORDER or a PLACEMENT change, never an extra deploy: the deploy cadence is
        # what wins with this deck (wins run 8-12 deploys/min, losses below 6), so a switch that spends
        # elixir on defence loses tempo and loses the match. Measured that the hard way: an "intercept
        # the air threat" switch took cycle-only from 82.5% to 42.5% against the air archetype.
        cheap = sorted(hand, key=lambda h: h["cost"])
        if not cheap or e + 1e-9 < cheap[0]["cost"]:
            log("idle")
            return None

        pick = cheap[0]
        lane = rng.choice([0, 1])

        if tag == "air":
            # they fly: churn anti-air bodies first instead of the cheapest ground card
            aa = [h for h in cheap if h["name"] in ANTI_AIR]
            if aa:
                pick = aa[0]
                log("adapt:air:anti-air-first")
            else:
                log("adapt:air:no-anti-air")

        elif tag == "beatdown":
            # they brought a 7-8 cost win condition: keep the tank-killer OUT of the cycle until the
            # tank is actually on the board, then send it first
            tanks = [f for f in threats if f["hp"] >= 1500 or f["card"] in
                     ("Golem", "Giant", "Pekka", "RoyalGiant", "ElectroGiant", "LavaHound")]
            names = [h["name"] for h in cheap]
            if tanks:
                killer = [h for h in cheap if h["name"] == TANK_KILLER]
                if killer:
                    pick = killer[0]
                    log("adapt:beatdown:killer-on-tank")
                else:
                    log("adapt:beatdown:tank-no-killer")
            else:
                keep = [h for h in cheap if h["name"] != TANK_KILLER]
                if keep and len(keep) < len(cheap):
                    pick = keep[0]
                    log("adapt:beatdown:save-killer")
                else:
                    log("adapt:beatdown:nothing-to-save")

        elif tag == "siege":
            # a building does not move: churn on the other lane, out of its range
            buildings = [f for f in foes if f["kind"] == "BUILDING"]
            if buildings:
                bl = 0 if buildings[0]["tx"] < 9 else 1
                lane = 1 - bl
                log("adapt:siege:far-lane")

        elif tag == "spellbait":
            # A bait deck has the lowest DPS of the five, so the answer is the opposite of what felt
            # right: CONCENTRATE on one tower (splitting the churn halved progress, 52.5% vs 62.5%),
            # and pick the lane their Princess/defence is not standing in.
            weak = [t for t in v.foe_towers if t["tower_slot"] in (1, 2)]
            if weak:
                lane = 0 if min(weak, key=lambda u: u["hp"])["tx"] < 9 else 1
            log("adapt:bait:concentrate")

        else:
            log(f"cycle:{pick['name']}")

        return (pick["name"], x_for(team, lane), y_for(team, CYCLE_Y.get(pick["name"], 12.0)))

    p.stats = stats
    p.read = read
    p.name = name or ("adaptive" if not oracle_tag else f"oracle:{oracle_tag}")
    return p


if __name__ == "__main__":
    # identification accuracy on synthetic reveal sequences from the archetype decks
    import opponents as OPP
    print("signal coverage per archetype deck (cost-weighted, as DeckRead does it):")
    for name, spec in OPP.ARCHETYPES.items():
        sc = {tag: sum(max(1, S.card_info(c)["elixir"] - 2) for c in (set(spec["deck"]) & cards)
                       if c in _KNOWN)
              for tag, cards in SIGNALS.items()}
        print(f"  {name:10} {sc}  -> argmax {max(sc, key=lambda k: sc[k])}")
    print("\nDeckRead is exercised end-to-end by exp6_adapt.py (accuracy is printed there).")
