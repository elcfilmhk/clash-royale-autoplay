import re, glob, os, statistics, math, sys

def firstlost(body):
    ev = [float(x) for x in re.findall(r'\[towers\] LOST a tower at t=\s*([\d.]+)s', body)]
    out = []
    for x in sorted(ev):
        if not out or x - out[-1] >= 2: out.append(x)
    return min(out) if out else None

def stats(pattern):
    files = sorted(glob.glob(os.path.expanduser(pattern)))
    w = n = 0; fl = []; wins_by_block = []
    for f in files:
        t = open(f, errors='replace').read()
        blocks = re.split(r'(?m)^=== match (\d+) ', t)
        bw = bn = 0
        for i in range(1, len(blocks), 2):
            body = blocks[i+1]
            m = re.search(r'RESULT:\s*(win|loss)', body)
            if not m: continue
            n += 1; bn += 1
            if m.group(1) == 'win': w += 1; bw += 1
            x = firstlost(body)
            if x is not None: fl.append(x)
        if bn: wins_by_block.append((os.path.basename(f), bw, bn))
    p = w/n
    z = 1.96; d = 1+z*z/n; c = p+z*z/(2*n); mm = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))
    print(pattern, 'files', len(files), 'matches', n, 'W', w, 'L', n-w, f'{100*p:.1f}%', 'CI', round(100*(c-mm)/d,1), round(100*(c+mm)/d,1))
    print('tower firstlost n', len(fl), 'median', round(statistics.median(fl),1) if fl else None)
    print(wins_by_block)
    return w, n, fl

w1, n1, fl1 = stats('~/.hermes/cra/daily/2026-12-18-ladder-run*.out')
w2, n2, fl2 = stats('~/.hermes/cra/daily/2026-12-19-ladder-run*.out')
