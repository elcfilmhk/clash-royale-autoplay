import sys, time
sys.path.insert(0, "/Users/jerryho/.hermes/cache/scratch/cra/runs/daily")
from ui import *

# open the Royale Pass by tapping the banner text (never a stored coordinate)
ls = ocr(snap("a0"))
hit = [l for l in ls if "皇室通行券" in l["text"]]
print("banner hits:", hit)
assert hit, "pass banner text not found"
tap(hit[0]["cx"], hit[0]["cy"], 4.0)
print("---- after tap ----")
show("a1")
