"""Per-run weight of the non-ASCII feature in the generic STY detector, and how
often that feature is non-zero in its training data."""
import json, numpy as np, detectors as Dm
U = [json.loads(l) for l in open('data/all.jsonl', encoding='utf-8')]
pool = np.array([u['pool'] for u in U]); src = np.array([u['source'] for u in U]); y = np.array([u['label'] for u in U])
train_pk = sorted({s for s, p in zip(src, pool) if p == 'TRAIN' and s and '==' in s})
out = dict(weight=[], nonzero_share=[])
for rep in range(5):
    cal_pk = set(np.random.RandomState(rep).choice(train_pk, 4, replace=False))
    tr = np.array([i for i in range(len(U)) if pool[i] == 'TRAIN' and src[i] not in cal_pk])
    d = Dm.STY().fit([U[i]['code'] for i in tr], y[tr])
    names = Dm.STY_NAMES; j = names.index('nonascii')
    out['weight'].append(float(d.m[-1].coef_[0][j]))
    X = Dm.style_matrix([U[i]['code'] for i in tr])
    out['nonzero_share'].append(float((X[:, j] > 0).mean()))
json.dump(out, open('results/sty_nonascii.json', 'w'), indent=1); print(out)
