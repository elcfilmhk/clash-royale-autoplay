import json, sys, urllib.request

token = open('/tmp/ght.txt').read().strip()
body = open('/tmp/pr_body.md').read()
repo = 'elcfilmhk/clash-royale-autoplay'
payload = {
    'title': 'fix: read RESULT fields by name so a new field cannot zero a block',
    'head': 'fix/block-summary-named-fields-v2',
    'base': 'main',
    'body': body,
}
req = urllib.request.Request(
    'https://api.github.com/repos/%s/pulls' % repo,
    data=json.dumps(payload).encode(),
    headers={'Authorization': 'token ' + token, 'Accept': 'application/vnd.github+json',
             'Content-Type': 'application/json'},
    method='POST')
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
        print('created', d.get('number'), d.get('html_url'), 'state', d.get('state'))
except urllib.error.HTTPError as e:
    print('HTTP', e.code, e.read().decode()[:800])
