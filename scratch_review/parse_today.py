import re, statistics, json, math
from pathlib import Path

files = [Path.home()/f".hermes/cra/daily/2026-12-23-ladder-run{i}.out" for i in range(1,6)]
text = "\n".join(p.read_text(errors="replace") for p in files)

# split into matches on the === match header
blocks = re.split(r"^=== match.*===\s*$", text, flags=re.M)[1:]
print("matches found:", len(blocks))

W=L=0
results=[]
depm=[]; defends=[]; deploys=[]; starved_dpm=0
first_loss=[]; lost_events=0; took_events=0
short_matches=[]
seq=[]
for b in blocks:
    m = re.search(r"RESULT:\s*(win|loss)\b.*?deploys=(\d+)\s+defends=(\d+)\s+attempts=(\d+)\s+streak=(\d+)", b)
    if m:
        v,dep,de,att,st = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5))
        W += v=="win"; L += v=="loss"; seq.append("W" if v=="win" else "L")
        deploys.append(dep); defends.append(de)
    else:
        continue
    dm = re.search(r"deploys/min:\s*([\d.]+)\s*\(confirmed; attempts=(\d+)\)", b)
    if dm:
        depm.append(float(dm.group(1)))
    # debounced tower lines
    lost=[]; took=[]
    for line in b.splitlines():
        mm = re.search(r"\[towers\]\s+(LOST|TOOK) a tower at t=([\d.]+)s", line)
        if not mm: continue
        kind, t = mm.group(1), float(mm.group(2))
        lst = lost if kind=="LOST" else took
        if lst and t - lst[-1] < 8:   # same event double-logged
            continue
        lst.append(t)
    lost_events += len(lost); took_events += len(took)
    if lost: first_loss.append(lost[0])
    # match duration
    dm2 = re.search(r"\[campaign\] result screen at t=(\d+)s", b)
    d2 = re.search(r"match over after (\d+)s", b)
    dur = int(dm2.group(1)) if dm2 else (int(d2.group(1)) if d2 else None)
    if dur is not None and dur < 120:
        shorts.append if False else None
        short_matches.append(dur)

print(f"W-L {W}-{L} n={W+L} wr={100*W/(W+L):.1f}%")
print(f"seq: {''.join(seq)}")
# wilson
def wilson(w,n,z=1.96):
    p=w/n; d=1+z*z/n; c=p+z*z/(2*n); mm=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return (100*max(0,(c-mm)/d), 100*min(1,(c+mm)/d))
print("wilson95", wilson(W,W+L))
best=cur=0
for ch in seq:
    cur=cur+1 if ch=="W" else 0; best=max(best,cur)
print("longest streak", best)
print("deploys/min n=%d mean=%.2f median=%.2f min=%.2f max=%.2f" % (len(depm), statistics.mean(depm), statistics.median(depm), min(depm), max(depm)))
print("deploys/min<5 (starved):", sum(1 for x in depm if x<5), "of", len(depm))
print("deploys/min<6:", sum(1 for x in depm if x<6))
print("deploys mean %.1f  defends mean %.1f" % (statistics.mean(deploys), statistics.mean(defends)))
print("starved(deploys<15):", sum(1 for d in deploys if d<15))
print("tower lost events", lost_events, "took events", took_events, "matches with a loss", len(first_loss))
if first_loss:
    print("first-loss median %.1fs mean %.1fs min %.1fs max %.1fs" % (statistics.median(first_loss), statistics.mean(first_loss), min(first_loss), max(first_loss)))
print("short(<120s) matches:", short_matches)
