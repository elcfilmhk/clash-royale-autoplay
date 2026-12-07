"""Match runner + first strategy ladder.

A policy is a callable:  policy(team, state, view) -> (card_name, tile_x, tile_y) | None
`view` gives cheap helpers (legal cells, enemy units, our units).
Decisions are requested every DECIDE_EVERY ticks (CR command delay ~ 1 s => 20 ticks).
"""
import random
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import sim as S

DECIDE_EVERY = 20          # ticks between decisions
TICKS_PER_MATCH = 6000     # 3:00 + 2:00 overtime at 20 ticks/s (matches that tie go to OT)
ELIXIR_PER_TICK = 1 / 2800.0   # 1 elixir / 2.8 s


def tile_to_xy(tx, ty):
    return int(tx * S.TILE), int(ty * S.TILE)


def own_zone(team):
    """legal tile range (y) for a troop deploy, measured with `probe_legal.py`.

    Team 1's old band started at y=17.0, which is WATER (`check_deploy` -> 6) and the command was
    silently dropped by the runner; the first legal tile is 20.0.
    """
    if team == 0:
        return (2.0, 14.0)
    return (20.0, 29.0)


def opponent_zone(team):
    if team == 0:
        return (20.0, 29.0)
    return (2.0, 14.0)


class View:
    """Convenience wrapper handed to policies."""

    def __init__(self, game, team):
        self.game = game
        self.team = team
        st = game.state()
        self.state = st
        self.players = st["players"]
        self.me = st["players"][team]
        self.foe = st["players"][1 - team]
        self.units = st["units"]
        self.my_units = [u for u in self.units if u["team"] == team]
        self.foe_units = [u for u in self.units if u["team"] != team]
        self.my_towers = [u for u in self.my_units if u["tower_slot"] >= 0]
        self.foe_towers = [u for u in self.foe_units if u["tower_slot"] >= 0]

    def enemy_cards_known(self):
        """Cards seen in the opponent's hand (approximate: nothing hidden info here)."""
        return []

    def hand_names(self):
        return [h["name"] for h in self.me["hand"]]

    def legal_cells(self, card_name, n=40, rng=None):
        rng = rng or random
        lo, hi = own_zone(self.team)
        cid = S.card_id(card_name)
        out = []
        for _ in range(n * 6):
            tx = rng.uniform(1.0, 17.0)
            ty = rng.uniform(lo, hi)
            x, y = tile_to_xy(tx, ty)
            if self.game.legal(self.team, cid, x, y):
                out.append((tx, ty))
                if len(out) >= n:
                    break
        return out

    def back_cell(self, lane=0):
        """A safe back-of-our-half cell."""
        lo, hi = own_zone(self.team)
        tx = 5.0 if lane == 0 else 13.0
        ty = lo + 0.6
        return (tx, ty)


def play_match(policy_a, policy_b, seed=0, deck_a=None, deck_b=None, ticks=TICKS_PER_MATCH,
               decide_every=DECIDE_EVERY, rng_seed=None, verbose=False, command_delay_ticks=0):
    rng = random.Random(rng_seed if rng_seed is not None else seed)
    g = S.Sim(deck_a, deck_b, seed=seed, command_delay_ticks=command_delay_ticks)
    pols = {0: policy_a, 1: policy_b}
    events = []
    next_decide = 100
    while g.state()["tick"] < ticks:
        st = g.state()
        if st["game_over"]:
            break
        if st["tick"] >= next_decide:
            next_decide += decide_every
            cmds = []
            cmd_cards = []
            for team in (0, 1):
                v = View(g, team)
                try:
                    act = pols[team](team, st, v, rng)
                except Exception as e:
                    act = None
                    if verbose:
                        print("policy error", team, e)
                if not act:
                    continue
                card, tx, ty = act
                names = [h["name"] for h in v.me["hand"]]
                if card not in names:
                    continue
                slot = names.index(card)          # the engine wants the HAND SLOT index
                cost = S.card_info(card)["elixir"]
                if v.me["elixir"] + 1e-9 < cost:
                    continue
                x, y = tile_to_xy(tx, ty)
                if not g.legal(team, slot, x, y):
                    continue
                cmds.append((team, slot, x, y))
                cmd_cards.append(card)
            if cmds:
                res = g.step(cmds, 1)
                for c, cname in zip(cmds, cmd_cards):
                    events.append(dict(tick=st["tick"] + 1, team=c[0], card=cname,
                                       slot=c[1], tx=c[2] / S.TILE, ty=c[3] / S.TILE,
                                       elixir_before=None))
        else:
            g.step([], 1)
    st = g.state()
    return dict(seed=seed, winner=st["winner"], crowns=[p["crowns"] for p in st["players"]],
                tower_hp=[p["tower_hp"] for p in st["players"]], ticks=st["tick"],
                game_over=st["game_over"], events=events,
                # damage DEALT by team 0 = HP missing from team 1's towers; LOST = missing from team 0
                tower_dealt=[st["players"][1]["tower_max_hp"][i] - st["players"][1]["tower_hp"][i]
                             for i in range(3)],
                tower_lost=[st["players"][0]["tower_max_hp"][i] - st["players"][0]["tower_hp"][i]
                            for i in range(3)])


def royale_reason(code):
    try:
        return S.royalesim.DEPLOY_REASONS[code]
    except Exception:
        return code
