import os,glob,time,re,math,sys
sys.path.insert(0,'tools')
import block_summary as bs
files=[f for f in sorted(glob.glob('/Users/jerryho/.hermes/cra/daily/*.out'), key=os.path.getmtime)
       if os.path.getmtime(f)>=time.mktime(time.strptime('2026-12-14','%Y-%m-%d')) and 'campaign' not in f and 'onegame' not in f and 'campcap' not in f]
def wilson(w,n,z=1.96):
    if n==0: return (0,0)
    p=w/n; d=1+z*z/n; c=p+z*z/(2*n); m=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return (max(0,(c-m)/d), min(1,(c+m)/d))
tot=[]
for f in files:
    text=open(f,errors='ignore').read()
    runs=bs.parse_runs(text)
    for i,run in enumerate(runs):
        rows=run['rows']
        if not rows: continue
        w=sum(1 for r in rows if r['verdict']=='win'); n=len(rows)
        lo,hi=wilson(w,n)
        mt=time.strftime('%m-%d %H:%M', time.localtime(os.path.getmtime(f)))
        troph=re.findall(r'our trophies: (\S+)', text)
        deltas=[r['delta'] for r in rows if r['delta'] is not None]
        tot.append((mt,os.path.basename(f),i,run['version'],run['build'],run['trophies_before'],n,w,n-w,round(100*w/n,1),round(100*lo,1),round(100*hi,1),sum(deltas),len(deltas),troph[-1] if troph else None))
for t in tot: print(' | '.join(str(x) for x in t))
print('BLOCKS',len(tot),'MATCHES',sum(t[6] for t in tot),'W',sum(t[7] for t in tot))
