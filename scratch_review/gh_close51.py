import json, urllib.request, urllib.error

token = open('/tmp/ght.txt').read().strip()
repo = 'elcfilmhk/clash-royale-autoplay'
H = {'Authorization': 'token ' + token, 'Accept': 'application/vnd.github+json',
     'Content-Type': 'application/json'}


def call(method, url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=H, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:400]


for n in (48, 49):
    code, d = call('GET', 'https://api.github.com/repos/%s/pulls/%d' % (repo, n))
    print(n, 'http', code, 'mergeable', d.get('mergeable'), d.get('mergeable_state'), 'files', d.get('changed_files'),
          'add', d.get('additions'), 'del', d.get('deletions'), 'head', d.get('head', {}).get('sha'))

# close 51 with a comment
note = ("Closing this duplicate: the branch is based on the local `main` (819cc1a), which is 145 commits ahead of "
        "`origin/main` (8a3843a), so the PR shows 6,359 files and `mergeable: false`. The identical patch against "
        "`origin/main` is already #48 (same commit 79a7373, cherry-picked here as db2a352) — use that one. "
        "The change was also applied to the local `main` checkout, which is the tree the daily review job runs from.")
code, d = call('POST', 'https://api.github.com/repos/%s/issues/51/comments' % repo, {'body': note})
print('comment', code, d.get('html_url') if isinstance(d, dict) else d)
code, d = call('PATCH', 'https://api.github.com/repos/%s/pulls/51' % repo, {'state': 'closed'})
print('close51', code, d.get('state') if isinstance(d, dict) else d)
