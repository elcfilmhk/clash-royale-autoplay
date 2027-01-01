import json

rows = [json.loads(l) for l in open('/Users/jerryho/.hermes/cache/scratch/cra/runs/results.jsonl') if l.strip()]
for r in rows[-30:]:
    print(r.get('ts'), r.get('strategy'), r.get('verdict'), 'our=', r.get('our_trophies'),
          'd=', r.get('trophy_delta'), 'dep=', r.get('deploys'), 'dur=', r.get('duration_s'))
print(len(rows))
