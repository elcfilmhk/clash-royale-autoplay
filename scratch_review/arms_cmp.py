import glob, json, math, os, re, statistics
src=open('review_parse.py').read(); cut=src.index('files = sorted(glob.glob')
ns={}; exec(src[:cut], ns)
parse=ns['parse']; natkey=ns['natkey']; wilson=ns['wilson']
from collections import defaultdict
per=defaultdict(lambda: [0,0])
allrows=[]
for day in ('2026-12-22','2026-12-23'):
    for f in sorted(glob.glob(ns['DAILY']+f"/{day}-ladder-run*.out"), key=natkey):
        r=parse(f)
        for m in r['matches']:
            if not m.get('verdict'): continue
            per[(day, m['strategy'])][0]+= m['verdict']=='win'
            per[(day, m['strategy'])][1]+= 1
            allrows.append((day,m))
for k in sorted(per):
    w,n=per[k]; print(k, f"{w}/{n} = {100*w/n:.1f}%", [round(100*x,1) for x in wilson(w,n)])
def lchoose(n,k): return math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)
def logpmf(k,a,b,n): return lchoose(a,k)+lchoose(b,n-k)-lchoose(a+b,n)
def fisher(a,b,c,d):
    n=a+b+c+d; r1=a+b; obs=logpmf(a,a+c,b+d,r1); lo=max(0,r1-(b+d)); hi=min(a+c,r1); tot=0.0
    for k in range(lo,hi+1):
        lp=logpmf(k,a+c,b+d,r1)
        if lp<=obs+1e-9: tot+=math.exp(lp)
    return min(1.0,tot)
y22=per[('2026-12-22','v7.23.0')]; yall=[sum(per[('2026-12-22',s)][0] for s in dict.fromkeys(k[1] for k in per) if k[0]=='2026-12-22'), sum(per[('2026-12-22',s)][1] for s in dict.fromkeys(k[1] for k in per) if k[0]=='2026-12-22')]
print('yest all', yall)
print('today v7.23 23/49 vs yest all', fisher(23,26,yall[0],yall[1]-yall[0]))
print('today v7.23 23/49 vs yest v7.23', y22, fisher(23,26,y22[0],y22[1]-y22[0]))
# deploy/tower same-build
for label,day in (('yest','2026-12-22'),('today','2026-12-23')):
    rows=[m for d,m in allrows if d==day and m['strategy']=='v7.23.0']
    dpm=[m['dpm'] for m in rows if m['dpm']]; fl=[m['first_lost'] for m in rows if m['first_lost'] is not None]
    print(label,'v7.23 n',len(rows),'dpm mean %.2f median %.2f <5:%d'%(statistics.mean(dpm),statistics.median(dpm),sum(1 for x in dpm if x<5)),
          'deploys %.1f defends %.1f'%(statistics.mean([m['deploys'] for m in rows]),statistics.mean([m['defends'] for m in rows])),
          'firstlost median %.1f (n=%d)'%(statistics.median(fl),len(fl)) if fl else 'none')
