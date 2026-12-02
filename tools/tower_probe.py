import sys, time
sys.path.insert(0, "/Users/jerryho/repos/clash-royale-autoplay")
from autoplay.runner import Runner
from autoplay import engine

r = Runner("v5")
if r.ensure_lobby() != "battle":
    print("no battle"); sys.exit(0)
t0 = time.time()
print(f"{'t':>6} {'elix':>5} {'enemy towers w':>16} {'our towers w':>14}  action")
while time.time() - t0 < 190:
    st = r.sen.read(r.snap())
    if st["elixir"] is None:
        print("match over"); break
    ew = tuple(sorted((b["w"] for b in st.get("enemy_towers", [])), reverse=True))
    ow = tuple(sorted((b["w"] for b in st.get("our_towers", [])), reverse=True))
    act = engine.decide(st, r.strategy)
    print(f"{time.time()-t0:6.1f} {st['elixir']:5.2f} {str(ew):>16} {str(ow):>14}  "
          + (f"{act['reason'][:40]} -> {act['card']['name']}" if act else "hold"))
    if act:
        r.deploy(act["card"], act["target"])
        time.sleep(1.6)
    else:
        time.sleep(1.4)
