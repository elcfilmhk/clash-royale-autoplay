"""Distillation: small decision model that imitates the rule teacher, then plays in the simulator.

Teacher = the fully-unlocked rule policy (strategies.reference()). Student = sklearn models:
  * card classifier  (DecisionTree / HistGradientBoosting)
  * cell regressor   (2 outputs, x and y) or a per-card grid classifier
The point is the long-run goal: a tiny, fast, local decision model (Jev-style) that reproduces the
teacher at ~microseconds per decision instead of an LLM's seconds.
"""
import sys, os, json, time, random, pickle
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import sim as S
import runner as R
import strategies as ST

CARDS = ["Knight", "Firecracker", "Minions", "Arrows", "Fireball", "Giant", "MiniPekka", "Valkyrie"]
IDX = {c: i for i, c in enumerate(CARDS)}


def feats(v, team):
    me = v.players[team]
    foe = v.players[1 - team]
    mine = [u for u in v.units if u["team"] == team and u["kind"] == "TROOP"]
    theirs = [u for u in v.units if u["team"] != team and u["kind"] == "TROOP"]
    my_t = [u for u in v.my_towers if u["tower_slot"] in (1, 2)]
    foe_t = [u for u in v.foe_towers if u["tower_slot"] in (1, 2)]
    hand = [h["name"] for h in me["hand"]]
    f = [me["elixir"] / 10.0, v.state["tick"] / 6000.0, 1.0 if v.state.get("overtime") else 0.0,
         me["crowns"], foe["crowns"], len(mine) / 5.0, len(theirs) / 5.0]
    f += [1.0 if c in hand else 0.0 for c in CARDS]                       # 8
    f += [me["tower_hp"][i] / max(me["tower_max_hp"][i], 1) for i in range(3)]   # 3
    f += [foe["tower_hp"][i] / max(foe["tower_max_hp"][i], 1) for i in range(3)]  # 3
    # nearest enemy to our king tower, in tiles, and its lane
    if theirs:
        ty = [u["ty"] if team == 0 else 32 - u["ty"] for u in theirs]
        near = min(ty)
        f += [near / 32.0, 1.0 if theirs[int(np.argmin(ty))]["tx"] < 9 else 0.0,
              sum(1 for t in ty if t < 16) / 5.0]
    else:
        f += [1.0, 0.0, 0.0]
    if mine:
        fy = [u["ty"] if team == 0 else 32 - u["ty"] for u in mine]
        f += [max(fy) / 32.0, 1.0 if mine[int(np.argmax(fy))]["tx"] < 9 else 0.0]
    else:
        f += [0.0, 0.0]
    # weakest enemy princess tower + which lane
    if foe_t:
        w = min(foe_t, key=lambda u: u["hp"] / max(u["hp"], 1e-9))
        f += [min(u["hp"] / max(u["max_hp"], 1) for u in foe_t), 1.0 if w["tx"] < 9 else 0.0]
    else:
        f += [0.0, 0.0]
    return np.array(f, dtype=np.float32)


def collect(teacher, opponent, n_matches=200, seed0=5000):
    """Returns features, card labels (8 cards + 1 for 'no play'), and cell labels."""
    X, Yc, Yy = [], [], []
    for i in range(n_matches):
        rec = []

        def wrapped(team, st, v, rng, _t=teacher, _rec=rec):
            act = _t(team, st, v, rng)
            f = feats(v, team)
            if act:
                _rec.append((f, act[0], act[1], act[2]))
            else:
                _rec.append((f, None, 0.0, 0.0))
            return act

        R.play_match(wrapped, opponent, seed=seed0 + i, rng_seed=seed0 + i, ticks=4600)
        for f, card, x, y in rec:
            X.append(f)
            Yc.append(IDX[card] if card in IDX else 8)      # 8 == "no play"
            Yy.append([x, y])
    return np.asarray(X), np.asarray(Yc), np.asarray(Yy)


class Student:
    """Card classification + discrete cell classification (k-means cells from the teacher)."""

    def __init__(self, card_model, cell_model, cells, name="student"):
        self.card_model = card_model
        self.cell_model = cell_model
        self.cells = cells
        self.name = name
        self.stats = {"calls": 0, "noop": 0, "illegal_fix": 0}

    def _legalish(self, v, team, card, x, y):
        """Nudge a chosen cell off the king-tower footprint (x~9, y<5) and into our half."""
        if 0 <= y <= 5 and abs(x - 9) < 1.6:
            x = 6.0 if x < 9 else 12.0
            self.stats["illegal_fix"] += 1
        if card not in ("Arrows", "Fireball"):
            if team == 0:
                y = min(15.0, max(4.2, y))
            else:
                y = min(27.8, max(17.0, y))
        return x, y

    def __call__(self, team, st, v, rng):
        self.stats["calls"] += 1
        f = feats(v, team)[None, :]
        ci = int(self.card_model.predict(f)[0])
        if ci >= len(CARDS):
            self.stats["noop"] += 1
            return None
        card = CARDS[ci]
        names = [h["name"] for h in v.me["hand"]]
        if card not in names or v.me["elixir"] + 1e-9 < S.card_info(card)["elixir"]:
            aff = [h for h in v.me["hand"] if h["cost"] <= v.me["elixir"]]
            if not aff:
                self.stats["noop"] += 1
                return None
            card = min(aff, key=lambda h: h["cost"])["name"]
        k = int(self.cell_model.predict(f)[0])
        x, y = self.cells[k]
        x, y = self._legalish(v, team, card, x, y)
        return (card, float(x), float(y))


def train(X, Yc, Yy, depth=12, k_cells=16):
    from sklearn.tree import DecisionTreeClassifier
    from sklearn.cluster import KMeans
    t0 = time.time()
    played = Yy[Yc < len(CARDS)]
    km = KMeans(n_clusters=k_cells, n_init=4, random_state=0).fit(played)
    cells = km.cluster_centers_
    # cell label for every sample: nearest cell to the teacher's actual cell
    lab = km.predict(Yy)
    cm = DecisionTreeClassifier(max_depth=depth, min_samples_leaf=15, random_state=0).fit(X, Yc)
    kmodel = DecisionTreeClassifier(max_depth=depth, min_samples_leaf=15, random_state=0).fit(X, lab)
    return Student(cm, kmodel, cells), time.time() - t0
if __name__ == "__main__":
    teacher = ST.reference()
    n = int(os.environ.get("N_TRAIN", "120"))
    print(f"collecting {n} teacher matches ...")
    t0 = time.time()
    X, Yc, Yy = collect(teacher, teacher, n_matches=n)
    print(f"  samples={len(X)} feats={X.shape[1]} in {time.time()-t0:.1f}s")

    ntr = int(0.8 * len(X))
    student, tt = train(X[:ntr], Yc[:ntr], Yy[:ntr])
    acc = float((student.card_model.predict(X[ntr:]) == Yc[ntr:]).mean())
    cell_pred = student.cells[student.cell_model.predict(X[ntr:])]
    mae = float(np.abs(cell_pred - Yy[ntr:]).mean())
    print(f"student trained in {tt:.1f}s | held-out card accuracy {acc*100:.1f}% | cell MAE {mae:.2f} tiles")
    print(f"  labels: cards={sorted(set(Yc.tolist()))} cells={len(student.cells)}")

    with open("student.pkl", "wb") as f:
        pickle.dump(("tree", student.card_model, student.cell_model, student.cells), f)
    with open("distill_report.json", "w") as f:
        json.dump(dict(samples=int(len(X)), card_acc=acc, cell_mae=mae, train_s=tt), f, indent=1)
