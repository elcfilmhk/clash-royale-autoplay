import json

d = json.load(open('/tmp/usr.json'))
print('user:', d.get('login'), d.get('message'))
p = json.load(open('/tmp/pulls.json'))
if isinstance(p, dict):
    print('err', p)
else:
    for x in p:
        print(x['number'], x['state'], x['merged_at'], x['title'][:70], x['head']['ref'], x['updated_at'])
