import re, glob, os

RESULT_RE = re.compile(r"RESULT:\s*(win|loss)\s*\((.*?)\)\s*deploys=(\d+)\s*defends=(\d+)\s+attempts=(\d+)\s+streak=(\d+)")
seq = []
for p in sorted(glob.glob(os.path.expanduser("~/.hermes/cra/daily/2026-12-18-ladder-run*.out"))):
    for line in open(p, errors='replace'):
        m = RESULT_RE.search(line)
        if m:
            seq.append('W' if m.group(1) == 'win' else 'L')
s = ''.join(seq)
print('n', len(s), 'W', s.count('W'), 'L', s.count('L'))
print('last10', s[-10:], 'W', s[-10:].count('W'), 'L', s[-10:].count('L'))
print('first10', s[:10])
print('full', s)
