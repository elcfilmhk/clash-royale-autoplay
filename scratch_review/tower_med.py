import re, statistics, glob, os

def med(paths):
    v=[]
    for path in paths:
        text=open(path,errors='replace').read()
        parts=re.split(r"=== match (\d+) \(strategy ([^)]+)\) ===", text)
        for i in range(1,len(parts),3):
            body=parts[i+2]
            if not re.search(r"RESULT:\s*(win|loss)", body): continue
            # debounce consecutive duplicate lines
            ev=[]
            for line in body.splitlines():
                m=re.search(r"\[towers\] (LOST|TOOK) a tower at t=([\d.]+)s", line)
                if not m: continue
                key=(m.group(1), m.group(2))
                if ev and ev[-1]==key: continue
                ev.append(key)
            lost=[float(t) for k,t in ev if k=='LOST']
            if lost: v.append(lost[0])
    return len(v), statistics.median(v)

for label,pat in [('today run1-3','~/.hermes/cra/daily/2026-12-28-ladder-run*.out'),
                  ('yday all','~/.hermes/cra/daily/2026-12-27-ladder-run*.out'),
                  ('yday run6','~/.hermes/cra/daily/2026-12-27-ladder-run6.out'),
                  ('today run3','~/.hermes/cra/daily/2026-12-28-ladder-run3.out')]:
    print(label, med(sorted(glob.glob(os.path.expanduser(pat)))))
