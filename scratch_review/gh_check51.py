import json, urllib.request

token = open('/tmp/ght.txt').read().strip()
req = urllib.request.Request(
    'https://api.github.com/repos/elcfilmhk/clash-royale-autoplay/pulls/51',
    headers={'Authorization': 'token ' + token, 'Accept': 'application/vnd.github+json'})
with urllib.request.urlopen(req, timeout=30) as r:
    d = json.load(r)
print('number', d['number'], 'state', d['state'], 'mergeable', d.get('mergeable'), d.get('mergeable_state'))
print('head', d['head']['sha'], d['head']['ref'], 'base', d['base']['sha'], d['base']['ref'])
print('changed_files', d['changed_files'], 'additions', d['additions'], 'deletions', d['deletions'], 'commits', d['commits'])
print('title', d['title'])
