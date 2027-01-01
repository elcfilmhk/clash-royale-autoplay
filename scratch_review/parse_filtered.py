import glob, json, math, os, re, statistics, sys
sys.argv = ['x', '2026-12-23']
src = open('review_parse.py').read()
# keep only functions, stop before the globbing block
cut = src.index('files = sorted(glob.glob')
ns = {}
exec(src[:cut], ns)
DAILY = ns['DAILY']; parse = ns['parse']; natkey = ns['natkey']; wilson = ns['wilson']
out = [parse(f) for f in sorted(glob.glob(f"{DAILY}/2026-12-23-ladder-run*.out"), key=natkey)][:5]
rows = [m for r in out for m in r['matches'] if m.get('verdict')]
n=len(rows); w=sum(1 for m in rows if m['verdict']=='win')
lo,hi=wilson(w,n)
seq=''.join('W' if m['verdict']=='win' else 'L' for m in rows)
best=cur=0
for ch in seq: cur=cur+1 if ch=='W' else 0; best=max(best,cur)
dpm=[m['dpm'] for m in rows if m['dpm']]; dur=[m['dur'] for m in rows if m['dur']]
dep=[m['deploys'] for m in rows]; de=[m['defends'] for m in rows]
fl=[m['first_lost'] for m in rows if m['first_lost'] is not None]
print('runs',len(out),'n',n,'W-L',w,n-w,'wr',round(100*w/n,1),'ci',[round(100*lo,1),round(100*hi,1)])
print('streak',best,'seq',seq)
print('dpm mean %.2f median %.2f min %.1f max %.1f, dpm<5: %d/%d'%(statistics.mean(dpm),statistics.median(dpm),min(dpm),max(dpm),sum(1 for x in dpm if x<5),len(dpm)))
print('deploys mean %.1f median %s, defends mean %.1f, starved<15 %d, dumped>40 %d'%(statistics.mean(dep),statistics.median(dep),statistics.mean(de),sum(1 for x in dep if x<15),sum(1 for x in dep if x>40)))
print('dur mean %.1f median %s'%(statistics.mean(dur),statistics.median(dur)))
print('first-lost n=%d median %.1f mean %.1f'%(len(fl),statistics.median(fl),statistics.mean(fl)))
print('took events', sum(len(m['took']) for m in rows))
tk=[m['trophy'] for m in rows if m['trophy'] is not None]
print('trophy known delta',sum(tk),'unread',sum(1 for m in rows if m['trophy'] is None),'n',len(rows))
# last 10
print('last10',seq[-10:])
# clips
cl=[{'video':m['video'],'deploys':m['deploys'],'dur':m['dur'],'verdict':m['verdict']} for m in rows if m['deploys']>=40 or (m['dur'] and m['dur']<120)]
print('clips',len(cl))
for c in cl: print('  ',c, 'exists' if c['video'] and os.path.exists('/Users/jerryho/.hermes/cache/scratch/cra/'+c['video']) else 'MISSING')
print('trophies hdr per run', [(r['file'][-8:], r['trophies_hdr']) for r in out])
# per-run winrate
for r in out:
    ms=[m for m in r['matches'] if m.get('verdict')]
    print(' run', r['file'][-8:], sum(1 for m in ms if m['verdict']=='win'), '-', sum(1 for m in ms if m['verdict']=='loss'), 'strat', r['strategy'])
json.dump({'day':'2026-12-23','matches':n,'wins':w,'losses':n-w,'seq':seq,'clips':cl}, open('today_v723.json','w'))
