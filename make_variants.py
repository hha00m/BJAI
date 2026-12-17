"""Precompute every counterfactual variant of every audit unit (human and AI).
work/variants.jsonl: one row per (unit, transform) that applies."""
import json
import transforms as T
U = [json.loads(l) for l in open('data/all.jsonl', encoding='utf-8')]
n = 0
with open('work/variants.jsonl', 'w', encoding='utf-8') as fh:
    for u in U:
        if u['pool'] == 'TRAIN':
            continue
        for name in T.TRANSFORMS:
            c = T.apply(name, u['code'])
            if c is not None:
                fh.write(json.dumps(dict(id=u['id'], tf=name, code=c), ensure_ascii=False) + '\n')
                n += 1
print(n, 'variants')
