import json, sys
d = json.load(open(sys.argv[1]))
if isinstance(d, dict):
    print(d)
else:
    for p in d:
        print(p['number'], '|', p['title'], '|', p['state'], '|', p['head']['ref'], '| merged:', p.get('merged_at'), '| mergeable:', p.get('mergeable'))
