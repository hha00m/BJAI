"""Sample human units whose task will be re-implemented by LLMs, and write
description-extraction batches (the describer sees the human code; the
generator later sees ONLY the description, never the human code)."""
import json, os, random
rng = random.Random(7)
H = [json.loads(l) for l in open('data/human.jsonl', encoding='utf-8')]
plan = {'LRN-EN': 240, 'LRN-L2': 240, 'EXP-EN': 150, 'EXP-L2': 150, 'TRAIN': 360}
os.makedirs('work/desc_in', exist_ok=True)
picked = []
for pool, n in plan.items():
    us = [u for u in H if u['pool'] == pool]
    # stratify by source so every repo/package contributes
    by = {}
    for u in us:
        by.setdefault(u['source'], []).append(u)
    for v in by.values():
        rng.shuffle(v)
    order = []
    while len(order) < min(n, len(us)):
        for s in sorted(by):
            if by[s]:
                order.append(by[s].pop())
    picked += order[:n]
B = 60
for i in range(0, len(picked), B):
    with open(f'work/desc_in/batch_{i // B:02d}.json', 'w', encoding='utf-8') as fh:
        json.dump([{'id': u['id'], 'unit_type': u['unit_type'], 'code': u['code']} for u in picked[i:i + B]],
                  fh, ensure_ascii=False, indent=0)
print(len(picked), 'units in', (len(picked) + B - 1) // B, 'batches')
