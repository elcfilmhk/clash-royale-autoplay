import re, glob, os, json, statistics, math

RESULT_RE = re.compile(r"RESULT:\s*(win|loss)\s*\((.*?)\)\s*deploys=(\d+)\s*defends=(\d+)(?:\s+attempts=(\d+))?\s*streak=(\d+)")
TROPHY_RE = re.compile(r"trophy ([+-]?\d+)")
TOWER_RE = re.compile(r"\[towers\] (LOST|TOOK) a tower at t=([\d.]+)s")
STARVED_RE = re.compile(r"defence-starved: (\d+) defends in ([\d.]+)s")


def parse(path):
    rows = []
    before = None
    ver = None
    txt = open(path, errors='replace').read()
    m = re.search(r"our trophies: (\S+)", txt)
    if m:
        before = int(m.group(1))
    m = re.search(r"^\s*strategy (v[\d.]+)", txt, re.M)
    if m:
        ver = m.group(1)
    towers = [(k, float(t)) for k, t in TOWER_RE.findall(txt)]
    for line in txt.splitlines():
        r = RESULT_RE.search(line)
        if r:
            t = TROPHY_RE.search(r.group(2))
            rows.append(dict(verdict=r.group(1), delta=int(t.group(1)) if t else None,
                             deploys=int(r.group(3)), defends=int(r.group(4)),
                             attempts=int(r.group(5)) if r.group(5) else None,
                             streak=int(r.group(6))))
    return dict(path=os.path.basename(path), ver=ver, before=before, rows=rows, towers=towers,
                starved_lines=[(int(a), float(b)) for a, b in STARVED_RE.findall(txt)])


files = sorted(glob.glob(os.path.expanduser("~/.hermes/cra/daily/2026-12-17-ladder-run*.out")) +
               glob.glob(os.path.expanduser("~/.hermes/cra/daily/2026-12-18-ladder-run*.out")))
data = [parse(f) for f in files]
for d in data:
    rows = d['rows']
    n = len(rows)
    w = sum(1 for r in rows if r['verdict'] == 'win')
    known = [r['delta'] for r in rows if r['delta'] is not None]
    after = d['before'] + sum(known) if d['before'] is not None and len(known) == n else None
    lost = [t for k, t in d['towers'] if k == 'LOST']
    took = [t for k, t in d['towers'] if k == 'TOOK']
    print(f"{d['path']:32s} v={d['ver']} n={n:2d} W-L={w}-{n-w} before={d['before']} after_sum={after} sumdelta={sum(known)} unreadable={n-len(known)} towers lost={lost} took={took} strvstarved={d['starved_lines']}")

for d in data:
    rows = d['rows']
    print(d['path'], [r['deploys'] for r in rows], [r['defends'] for r in rows])


def wilson(w, n, z=1.96):
    p = w / n
    den = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return 100 * (c - m) / den, 100 * (c + m) / den


def agg(ds, label):
    rows = [r for d in ds for r in d['rows']]
    n = len(rows)
    w = sum(1 for r in rows if r['verdict'] == 'win')
    seq = ''.join('W' if r['verdict'] == 'win' else 'L' for r in rows)
    best = cur = 0
    for ch in seq:
        cur = cur + 1 if ch == 'W' else 0
        best = max(best, cur)
    lo, hi = wilson(w, n)
    dep = statistics.mean(r['deploys'] for r in rows)
    print(f"[{label}] n={n} W={w} L={n-w} rate={100*w/n:.1f}% CI95=[{lo:.1f},{hi:.1f}] streak={best} seq={seq}")
    print(f"   deploys mean {dep:.1f} min {min(r['deploys'] for r in rows)} defends mean {statistics.mean(r['defends'] for r in rows):.1f}"
          f"  starved(<15)={sum(1 for r in rows if r['deploys']<15)} dumped(>40)={sum(1 for r in rows if r['deploys']>40)}"
          f"  deploys/min={dep/3.0:.1f}  defends/deploy={statistics.mean(r['defends'] for r in rows)/dep:.2f}")
    print(f"   attempts mean {statistics.mean(r['attempts'] for r in rows if r['attempts']):.1f}")
    return rows


yday = [d for d in data if '2026-12-17' in d['path']]
today = [d for d in data if '2026-12-18' in d['path']]
agg(yday, '2026-12-17 ALL')
agg(today, '2026-12-18 ALL')
agg([d for d in today if d['ver'] == 'v9.12.0'], '2026-12-18 v9.12')
agg([d for d in today if d['ver'] == 'v13.0.0'], '2026-12-18 v13.0')
agg([d for d in yday if d['ver'] == 'v9.12.0'], '2026-12-17 v9.12')
agg(today[-1:], '2026-12-18 LAST(run30)')

# tower loss timing across day + per-run
allrows = today
lost_times = [t for d in allrows for k, t in d['towers'] if k == 'LOST']
took_times = [t for d in allrows for k, t in d['towers'] if k == 'TOOK']
print('today LOST events', len(lost_times), sorted(lost_times))
print('today TOOK events', len(took_times), sorted(took_times))
if lost_times:
    print('median LOST t', statistics.median(lost_times))
ylost = [t for d in yday for k, t in d['towers'] if k == 'LOST']
ytook = [t for d in yday for k, t in d['towers'] if k == 'TOOK']
print('yday LOST events', len(ylost), sorted(ylost), 'median', statistics.median(ylost) if ylost else None)
print('yday TOOK events', len(ytook), sorted(ytook))

# per-match first tower lost vs duration: need match boundaries
