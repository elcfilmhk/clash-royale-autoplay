import sys
sys.path.insert(0, "/Users/jerryho/.hermes/cache/scratch/cra/simlab")
import sim as S
import royalesim

EQUIPPED = ["Knight", "Archer", "Minions", "Arrows", "Fireball", "Giant", "MiniPekka", "Musketeer"]
g = S.Sim(EQUIPPED, EQUIPPED, seed=1)
print("deploy reasons:", royalesim.DEPLOY_REASONS)
print("tower_positions:", g.b.tower_positions())
g.step([], 120)
print("tick after stepping:", g.state()["tick"])
for team in (0, 1):
    print("team", team)
    for ty in (2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 20.0, 24.0, 27.0, 29.0):
        codes = []
        for slot in (0, 1, 2, 3):
            r = g.b.check_deploy(team, slot, int(6.0 * S.TILE), int(ty * S.TILE))
            codes.append(int(r) if r is not None else None)
        print(f"  y={ty:5} codes={codes}")
