#!/usr/bin/env python3
import re, statistics, math, json, os, sys

def wilson(w, n, z=1.96):
    if n == 0: return (0, 0)
    p = w / n; d = 1 + z*z/n; c = p + z*z/(2*n)
    m = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return (max(0, (c-m)/d)*100, min(1, (c+m)/d)*100)

def deb(ev):
    out = []
    for x in sorted(ev):
        if not out or x - out[-1] >= 2: out.append(x)
    return out

def analyze(path):
    t = open(path, errors='replace').read()
    blocks = re.split(r'(?m)^=== match (\d+) ', t)
    ver = re.search(r'strategy (v[\d.]+)', t)
    deck = re.search(r'^deck (\S+): (.*)$', t, re.M)
    troph = re.search(r'our trophies: (\S+)', t)
    matches = []
    for i in range(1, len(blocks), 2):
        num = blocks[i]; body = blocks[i+1]
        res = re.search(r'RESULT:\s*(win|loss)\s*\(([^)]*)\)(.*)$', body, re.M)
        if not res: continue
        fields = dict(re.findall(r'\b(deploys|defends|streak|attempts)=(\d+)', res.group(3)))
        dur = re.search(r'match over after (\d+)s', body)
        dpm = re.search(r'deploys/min: ([\d.]+) \(confirmed; attempts=(\d+)\)', body)
        rec = re.search(r'recorded: (\S+)', body)
        losts = deb([float(x) for x in re.findall(r'\[towers\] LOST a tower at t=\s*([\d.]+)s', body)])
        tooks = deb([float(x) for x in re.findall(r'\[towers\] TOOK a tower at t=\s*([\d.]+)s', body)])
        tr = re.search(r'trophy ([+-]\d+)', res.group(2))
        matches.append(dict(n=int(num), verdict=res.group(1), deploys=int(fields['deploys']),
            defends=int(fields['defends']), attempts=int(fields.get('attempts', 0)),
            dur=int(dur.group(1)) if dur else None,
            dpm=float(dpm.group(1)) if dpm else None,
            clipped=rec.group(1) if rec else None,
            first_lost=min(losts) if losts else None, n_lost=len(losts), n_took=len(tooks),
            trophy=int(tr.group(1)) if tr else None))
    return dict(ver=ver.group(1) if ver else None, deck=deck.group(2).strip() if deck else None,
                trophies_before=troph.group(1) if troph else None, matches=matches)

for path in sys.argv[1:]:
    a = analyze(path)
    m = a['matches']; n = len(m); w = sum(x['verdict'] == 'win' for x in m)
    seq = ''.join('W' if x['verdict'] == 'win' else 'L' for x in m)
    best = cur = 0
    for c in seq:
        cur = cur + 1 if c == 'W' else 0; best = max(best, cur)
    lo, hi = wilson(w, n)
    print('==', os.path.basename(path), a['ver'], a['deck'], 'before', a['trophies_before'])
    print('n', n, 'W', w, 'L', n-w, 'rate', round(100*w/n, 1), 'CI', round(lo, 1), round(hi, 1), 'streak', best, 'seq', seq)
    dpms = [x['dpm'] for x in m if x['dpm']]
    print('deploys', [x['deploys'] for x in m], 'mean', round(statistics.mean(x['deploys'] for x in m), 1))
    print('attempts mean', round(statistics.mean(x['attempts'] for x in m), 1))
    print('dpm per match', dpms, 'median', round(statistics.median(dpms), 1))
    print('defends', [x['defends'] for x in m], 'mean', round(statistics.mean(x['defends'] for x in m), 1))
    print('starved(<15 deploys)', sum(x['deploys'] < 15 for x in m), 'dumped(>40)', sum(x['deploys'] > 40 for x in m))
    print('durations', [x['dur'] for x in m])
    print('trophy deltas known', [x['trophy'] for x in m], 'sum', sum(x['trophy'] for x in m if x['trophy'] is not None), 'unread', sum(x['trophy'] is None for x in m))
    print('first_lost', [x['first_lost'] for x in m])
    fl = [x['first_lost'] for x in m if x['first_lost'] is not None]
    print('first tower lost count', len(fl), 'median', round(statistics.median(fl), 1) if fl else None,
          'total LOST', sum(x['n_lost'] for x in m), 'total TOOK', sum(x['n_took'] for x in m))
    print('clips', [x['clipped'] for x in m])
    print('under120', [(x['n'], x['dur'], x['clipped']) for x in m if x['dur'] and x['dur'] < 120])
    print('40+deploys', [(x['n'], x['deploys'], x['clipped']) for x in m if x['deploys'] >= 40])
    print()
