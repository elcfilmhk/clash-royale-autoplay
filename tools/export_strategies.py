"""Export every registered strategy to strategies/<version>.json (single source of truth: strategy.py)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from autoplay.strategy import REGISTRY

out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "strategies")
os.makedirs(out_dir, exist_ok=True)
for key, s in sorted(REGISTRY.items()):
    path = os.path.join(out_dir, f"v{s.version}.json")
    with open(path, "w") as f:
        json.dump(s.to_dict(), f, indent=2, ensure_ascii=False)
        f.write("\n")
    print("wrote", path)
