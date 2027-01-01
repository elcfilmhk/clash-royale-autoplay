import glob, re, statistics, os
from collections import Counter
ns={}; src=open('review_parse.py').read(); exec(src[:src.index('files = sorted(glob.glob')], ns)
rows=[]
for i in (1,2,3,4,5):
    r=ns['parse'](os.path.expanduser(f'~/.hermes/cra/daily/2026-12-23-ladder-run{i}.out'))
    for m in r['matches']:
        if m.get('verdict'): rows.append(m)
for v in ('win','loss'):
    rs=[m for m in rows if m['verdict']==v]
    print(v, len(rs), 'with TOOK', sum(1 for m in rs if m['took']), 'with LOST', sum(1 for m in rs if m['lost']),
          'median n_took', statistics.median([len(set(m['took'])) for m in rs]), 'median n_lost', statistics.median([len(set(m['lost'])) for m in rs]))
print('n_took dist wins', Counter(len(set(m['took'])) for m in rows if m['verdict']=='win'))
print('n_lost dist wins', Counter(len(set(m['lost'])) for m in rows if m['verdict']=='win'))
print('n_lost dist losses', Counter(len(set(m['lost'])) for m in rows if m['verdict']=='loss'))
print('n_took dist losses', Counter(len(set(m['took'])) for m in rows if m['verdict']=='loss'))
# trophies per match: wins vs losses
import statistics as st
tw=[m['trophy'] for m in rows if m['verdict']=='win' and m['trophy'] is not None]
tl=[m['trophy'] for m in rows if m['verdict']=='loss' and m['trophy'] is not None]
print('win trophies n',len(tw),'mean',round(st.mean(tw),1),'loss trophies n',len(tl),'mean',round(st.mean(tl),1))
print('win unread', sum(1 for m in rows if m['verdict']=='win' and m['trophy'] is None), 'loss unread', sum(1 for m in rows if m['verdict']=='loss' and m['trophy'] is None))
# durations distribution and dpm outlier
print('durations<120', sorted([m['dur'] for m in rows if m['dur'] and m['dur']<120]))
print('top dpm', sorted([(m['dpm'],m['deploys'],m['dur'],m['verdict']) for m in rows if m['dpm']], reverse=True)[:4])
