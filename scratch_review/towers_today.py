import re, statistics
from pathlib import Path
files = [Path.home()/f".hermes/cra/daily/2026-12-23-ladder-run{i}.out" for i in range(1,6)]
allt=[]
for p in files:
    text=p.read_text(errors="replace")
    blocks=re.split(r"^=== match.*===\s*$", text, flags=re.M)[1:]
    for j,b in enumerate(blocks,1):
        res=re.search(r"RESULT:\s*(win|loss)", b)
        raw=[(m.group(1), float(m.group(2))) for m in re.finditer(r"\[towers\]\s+(LOST|TOOK) a tower at t=([\d.]+)s", b)]
        # also capture sense tower reads
        sense=re.findall(r"\[sense\].*towers ours=(\d+) theirs=(\d+)", b)
        allt.append((p.name,j,res.group(1) if res else "?", raw, sense[-1] if sense else None))
n=sum(1 for x in allt if x[3])
print("matches with any tower event:", n, "of", len(allt))
from collections import Counter
c=Counter(x[1] for x in allt)
for a in allt[:12]:
    print(a[0], a[1], a[2], "raw:", a[3], "last sense:", a[4])
# how many have duplicate identical lines
dups=sum(1 for x in allt for k in [1] if len(x[3])>len(set(x[3])))
print("matches with exact duplicate tower lines:", dups)
# LOST event counts per match
lost=[ [t for k,t in x[3] if k=="LOST"] for x in allt]
print("LOST per match dist:", Counter(len(set(t for t in l)) for l in lost))
# wins vs losses and whether first LOST
wins=[x for x in allt if x[2]=="win"]; losses=[x for x in allt if x[2]=="loss"]
print("wins:",len(wins),"with LOST:",sum(1 for x in wins if any(k=="LOST" for k,_ in x[3])),
      "| losses:",len(losses),"with LOST:",sum(1 for x in losses if any(k=="LOST" for k,_ in x[3])),
      "| losses with TOOK:", sum(1 for x in losses if any(k=="TOOK" for k,_ in x[3])))
