import json, sys
d = json.load(open(sys.argv[1]))
for p in d:
    if p['number'] in (48, 49, 50, 51):
        print(p['number'], p['state'], 'base:', p['base']['ref'], 'head:', p['head']['ref'], 'sha:', p['head']['sha'][:8], 'mergeable:', p.get('mergeable'), 'mergeable_state:', p.get('mergeable_state'), 'commits:', p.get('commits'), 'changed:', p.get('changed_files'), 'title:', p['title'])
