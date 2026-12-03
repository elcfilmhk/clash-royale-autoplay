"""Thin wrapper around RoyaleSim (MIT) for policy experiments.

Everything is expressed in *sim units*: 18,000 units per tile, arena 18 tiles wide x 32 tall.
Team 0 plays the bottom half (low y), team 1 the top half (high y).
"""
import json
import royalesim

TILE = 18000
TILES_W = 18
TILES_H = 32
RIVER_Y = 16 * TILE

OUR_DECK = ["Knight", "Firecracker", "Minions", "Arrows", "Fireball", "Giant", "MiniPekka", "Valkyrie"]

# The deck the account actually owns (`data/decks.json` -> "current-ladder"). `OUR_DECK` above is the
# original lab deck and is kept only so recorded experiments stay reproducible; it lists Firecracker and
# Valkyrie, which this account does not own. New experiments should pass OWNED_DECK explicitly
# (`live_policies.OUR_DECK` is the same list, and "Archers" is `Archer` in royalesim 0.1.63).
OWNED_DECK = ["Knight", "Archer", "Minions", "Arrows", "Fireball", "Giant", "MiniPekka", "Musketeer"]

_catalogue = None
_ids = None
_cards = None


def catalogue():
    global _catalogue, _ids, _cards
    if _catalogue is None:
        b = royalesim.Battle(card_names=None, slot_of_k=[[0, 1, 2], [0, 1, 2]])
        rows = json.loads(b.catalogue_json())
        _catalogue = rows
        _ids = {r[0]: i for i, r in enumerate(rows)}
        _cards = {r[0]: dict(zip(royalesim.CATALOGUE_FIELDS, r)) for r in rows}
    return _catalogue


def card_id(name):
    catalogue()
    if name not in _ids:
        raise KeyError(f"card {name!r} not in catalogue")
    return _ids[name]


def card_info(name):
    catalogue()
    return _cards[name]


def deck_ids(names):
    return [card_id(n) for n in names]


class Sim:
    def __init__(self, deck_a=None, deck_b=None, seed=0, shuffle=True, command_delay_ticks=0):
        self.b = royalesim.Battle(card_names=None, slot_of_k=[[0, 1, 2], [0, 1, 2]])
        self.deck_a = deck_ids(deck_a or OUR_DECK)
        self.deck_b = deck_ids(deck_b or OUR_DECK)
        self.seed = seed
        self.shuffle = shuffle
        self.command_delay_ticks = command_delay_ticks
        # NOTE: the delay must be set BEFORE reset (setting it after reset is ignored -- the same
        # bug RoyaleFish documents). Setting it inside reset() silently does nothing.
        if self.command_delay_ticks:
            self.b.set_command_delay_ticks(self.command_delay_ticks, self.command_delay_ticks)
        self.reset()

    def reset(self):
        self.b.reset(seed=self.seed, decks=[self.deck_a, self.deck_b], shuffle=int(self.shuffle),
                    start_tick=0, elixir_milli=[5000, 5000], tower_hp=None, spawns=[])
        self._last_cmd_tick = {}

    # -- stepping -----------------------------------------------------------
    def step(self, cmds, n=1):
        """cmds: list of (team, card_id, x, y). Returns engine results (reason codes)."""
        res = self.b.step(cmds, n)
        return res

    def state(self):
        st = json.loads(self.b.state_json())
        F = royalesim.ENTITY_FIELDS
        EF = royalesim.ENTITY_EXTRA_FIELDS
        players = []
        for p in st["players"]:
            hand = [dict(id=c, name=_cards_name(c), cost=p["hand_costs"][i],
                         kind=_cards_kind(c)) for i, c in enumerate(p["hand"])]
            players.append(dict(
                team=p["team"], elixir=p["elixir_milli"] / 1000.0,
                hand=hand, crowns=p["crowns"], tower_hp=list(p["tower_hp"]),
                tower_max_hp=list(p["tower_max_hp"]), next_card=_cards_name(p["next_card"]),
                next_cost=_cards_cost(p["next_card"]), pending=list(p.get("pending", [])),
            ))
        units = []
        for e in st["entities"]:
            d = dict(zip(F + EF, e + [0] * (len(F + EF) - len(e))))
            # NOTE: entity `kind` is an engine enum (0/1/2/3 = troop/projectile/tower...), NOT the card
            # kind. Policies filter on card kind ("TROOP"/"BUILDING"/"SPELL"), so derive it from the card.
            ckind = _cards_kind(d["card_id"]) if d["card_id"] >= 0 else "TOWER"
            units.append(dict(
                uid=d["uid"], team=d["team"], kind=ckind, entity_kind=d["kind"],
                card=_cards_name(d["card_id"]) if d["card_id"] >= 0 else None,
                card_id=d["card_id"], tower_slot=d["tower_slot"],
                x=d["x"], y=d["y"], hp=d["hp"], max_hp=d["max_hp"],
                flying=bool(d["flying"]), radius=d["radius"],
                role=d["unit_type"], level=d["level"],
                tx=d["x"] / TILE, ty=d["y"] / TILE,
            ))
        spells = []
        for s in st.get("spells", []):
            d = dict(zip(royalesim.SPELL_FIELDS, s))
            spells.append(dict(team=d.get("team"), card=_cards_name(d.get("card_id", -1)),
                               x=d.get("x"), y=d.get("y")))
        return dict(tick=st["tick"], tick_ms=st["tick_ms"], overtime=st.get("overtime"),
                    game_over=st.get("game_over"), winner=st.get("winner"),
                    players=players, units=units, spells=spells)

    # -- helpers ------------------------------------------------------------
    def legal(self, team, card, x, y):
        """True if a deploy command would be accepted (ignores elixir)."""
        try:
            r = self.b.check_deploy(team, card, x, y)
        except Exception:
            return False
        if r is None:
            return False
        return int(r) == 0          # 0 == DEPLOY_REASONS 'OK' (falsy!)

    def check(self, cmds):
        try:
            return self.b.check_deploy(*cmds)
        except Exception:
            return None

    def deploy_reasons(self, cmds, n=1):
        res = self.b.step(cmds, n)
        return [(r[1], royalesim.DEPLOY_REASONS[r[1]] if 0 <= r[1] < len(royalesim.DEPLOY_REASONS) else r[1])
                for r in (res or [])]


def _cards_name(cid):
    if cid is None or cid < 0:
        return None
    catalogue()
    rows = _catalogue
    return rows[cid][0] if cid < len(rows) else None


def _cards_cost(cid):
    if cid is None or cid < 0:
        return None
    catalogue()
    return _catalogue[cid][2]


def _cards_kind(cid):
    if cid is None or cid < 0:
        return None
    catalogue()
    return _catalogue[cid][8]
