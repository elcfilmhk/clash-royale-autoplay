import json, os
base = '/Users/jerryho/.hermes/cache/scratch/cra/'
d = json.load(open(base + 'scratch_review/today.json'))
clips = d['clips']
exist = [c for c in clips if os.path.exists(base + c['video'])]
missing = [c for c in clips if not os.path.exists(base + c['video'])]
print('clips', len(clips), 'exist', len(exist), 'missing', len(missing))
print('d40:', [c for c in clips if c['deploys'] >= 40])
print('first exist:', exist[:6])
print('shortest:', sorted(clips, key=lambda c: c['dur'])[:5])
print('archive dir:', os.path.isdir(os.path.expanduser('~/.hermes/cra/videos/2026-12-22')))
vd = base + 'runs/videos'
fs = os.listdir(vd)
print('runs/videos files', len(fs))
import time
ts = sorted(os.path.getmtime(os.path.join(vd, f)) for f in fs)
print('oldest', time.strftime('%m-%d %H:%M', time.localtime(ts[0])), 'newest', time.strftime('%m-%d %H:%M', time.localtime(ts[-1])))
