import sys, json

d = json.load(sys.stdin)
skip = {"matches", "runs"}
print(json.dumps({k: v for k, v in d.items() if k not in skip}, ensure_ascii=False)[:2000])
for r in d.get("runs", []):
    print("run:", {k: r.get(k) for k in ("matches", "wins", "losses", "start", "end", "build", "strategy")})
