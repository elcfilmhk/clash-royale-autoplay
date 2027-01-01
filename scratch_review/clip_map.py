import re, os, glob

path=os.path.expanduser('~/.hermes/cra/daily/2026-12-28-ladder-run3.out')
text=open(path,errors='replace').read()
parts=re.split(r"=== match (\d+) \(strategy ([^)]+)\) ===", text)
for i in range(1,len(parts),3):
    n=int(parts[i]); body=parts[i+2]
    r=re.search(r"RESULT:\s*(win|loss)", body)
    if not r: continue
    dur=re.search(r"match over after (\d+)s", body)
    dep=re.search(r"deploys=(\d+)", body)
    rec=re.search(r"^\s+recorded: (.+)$", body, re.M)
    clips=[c.strip().replace('runs/videos/','') for c in rec.group(1).split(',')] if rec else []
    dur=int(dur.group(1)) if dur else None
    dep=int(dep.group(1)) if dep else None
    if (dur is not None and dur<120) or (dep is not None and dep>=40):
        print(f"match {n}: {r.group(1)} dur={dur}s deploys={dep} clips={clips} exists={[os.path.exists('/Users/jerryho/.hermes/cache/scratch/cra/runs/videos/'+c) for c in clips]}")
print('max deploys', max(int(x) for x in re.findall(r'deploys=(\d+)', text)))
