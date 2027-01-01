import re, statistics, glob, os, sys

def parse(path):
    text=open(path,errors='replace').read()
    parts=re.split(r"=== match (\d+) \(strategy ([^)]+)\) ===", text)
    matches=[]
    for i in range(1,len(parts),3):
        n=int(parts[i]); strat=parts[i+1]; body=parts[i+2]
        r=re.search(r"RESULT:\s*(win|loss)\s*\(([^)]*)\)(.*)", body)
        if not r: continue
        fields=dict(re.findall(r"\b(deploys|defends|streak|attempts)=(\d+)", r.group(3)))
        if not fields: continue
        dur=re.search(r"match over after (\d+)s", body)
        dpm=re.search(r"deploys/min: ([\d.]+)", body)
        towers_lost=[float(x) for x in re.findall(r"\[towers\] LOST a tower at t=([\d.]+)s", body)]
        towers_took=[float(x) for x in re.findall(r"\[towers\] TOOK a tower at t=([\d.]+)s", body)]
        tribute=re.search(r"trophy ([+-]\d+)", r.group(2))
        matches.append(dict(n=n, verdict=r.group(1), deploys=int(fields['deploys']), defends=int(fields['defends']),
                            streak=int(fields['streak']), attempts=int(fields.get('attempts',0)),
                            dur=int(dur.group(1)) if dur else None, dpm=float(dpm.group(1)) if dpm else None,
                            lost=towers_lost, took=towers_took, trophy=int(tribute.group(1)) if tribute else None))
    return matches

paths=sys.argv[1:]
for path in paths:
    m=parse(path)
    if not m:
        print(os.path.basename(path), 'NO MATCHES'); continue
    w=sum(1 for x in m if x['verdict']=='win')
    durs=[x['dur'] for x in m if x['dur']]
    dpm=[x['dpm'] for x in m if x['dpm'] is not None]
    fl=[x['lost'][0] for x in m if x['lost']]
    slow=[x for x in m if x['dpm'] and x['dpm']<5]
    print(os.path.basename(path), f"n={len(m)} {w}W-{len(m)-w}L ({100*w/len(m):.1f}%)",
          f"dur med={statistics.median(durs):.0f}s [{min(durs)}-{max(durs)}]",
          f"dpm med={statistics.median(dpm):.1f} mean={statistics.mean(dpm):.1f} slow<5={len(slow)}",
          f"starved={sum(1 for x in m if x['deploys']<15)} defends_mean={statistics.mean(x['defends'] for x in m):.1f}",
          f"firstLost_events={len(fl)} med={statistics.median(fl) if len(fl)>=5 else 'n/a'}",
          f"took_events={sum(1 for x in m if x['took'])} trophy={sum(x['trophy'] for x in m if x['trophy'] is not None)} known={sum(1 for x in m if x['trophy'] is not None)}")
    print('  seq:', ''.join('W' if x['verdict']=='win' else 'L' for x in m))
    print('  last10:', ''.join('W' if x['verdict']=='win' else 'L' for x in m[-10:]), 'maxstreak', max(x['streak'] for x in m))
    print('  slow:', [(x['n'],x['dpm'],x['dur'],x['deploys']) for x in slow])
    print('  first-lost times:', sorted(round(v,0) for v in fl))
    print('  short(<120s):', [(x['n'],x['dur'],x['verdict']) for x in m if x['dur'] and x['dur']<120])
    print('  big(40+ deploys):', [(x['n'],x['deploys'],x['verdict']) for x in m if x['deploys']>=40])
