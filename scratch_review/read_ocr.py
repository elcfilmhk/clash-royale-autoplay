import json,sys,subprocess
p=sys.argv[1]
d=json.load(open(p))
for l in d['lines']:
    print(round(l['conf'],2), l['x0'], l['y0'], repr(l['text']))
