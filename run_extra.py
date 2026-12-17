"""Score the expert-script control group (data/extra.jsonl) with exactly the
models and thresholds of the stored G and D runs. Models are re-fitted on the
same training sets (all detectors are deterministic); the stored thresholds are
reused, and re-fitted scores on a sample of original items are checked against
the stored scores. Output: results/scores_extra_<REGIME>.npz"""
import json, sys, time
import numpy as np
from sklearn.model_selection import GroupKFold
import detectors as Dm

REGIME = sys.argv[1]   # G | D
U = [json.loads(l) for l in open('data/all.jsonl', encoding='utf-8')]
X = [json.loads(l) for l in open('data/extra.jsonl', encoding='utf-8')]
z = np.load(f'results/scores_{REGIME}.npz')
texts = [u['code'] for u in U]
xt = [u['code'] for u in X]
y = np.array([u['label'] for u in U]); pool = np.array([u['pool'] for u in U]); src = np.array([u['source'] for u in U])
DETS = [Dm.STY, Dm.CHR, Dm.PPL, Dm.GBM]
out, maxdev = {}, 0.0
rng = np.random.RandomState(0)

def fit(D, tr):
    return D().fit([texts[i] for i in tr], y[tr])

if REGIME == 'G':
    train_pk = sorted({s for s, p in zip(src, pool) if p == 'TRAIN' and s and '==' in s})
    reps = sorted({int(k.split('|')[1]) for k in z.files})
    ppl = None
    for rep in reps:
        r = np.random.RandomState(rep)
        cal_pk = set(r.choice(train_pk, 4, replace=False))
        tr = np.array([i for i in range(len(U)) if pool[i] == 'TRAIN' and src[i] not in cal_pk])
        chk = rng.choice(len(U), 40, replace=False)
        for D in DETS:
            t0 = time.time()
            if D is Dm.PPL and ppl is not None:
                m = ppl
            else:
                m = fit(D, tr)
                ppl = m if D is Dm.PPL else ppl
            dev = np.max(np.abs(m.score([texts[i] for i in chk]) - z[f'{D.name}|{rep}|s'][chk]))
            maxdev = max(maxdev, float(dev))
            cal_h = np.array([i for i in range(len(U)) if pool[i] == 'TRAIN' and src[i] in cal_pk and y[i] == 0])
            hs = m.score([texts[i] for i in cal_h])     # thresholds recomputed with the re-fitted model
            out[(D.name, rep)] = dict(s=m.score(xt).astype(np.float32), t5=float(np.quantile(hs, 0.95)),
                                     t1=float(np.quantile(hs, 0.99)),
                                     t5_stored=float(z[f'{D.name}|{rep}|t5']))
            print(REGIME, rep, D.name, f'{time.time() - t0:.0f}s dev={dev:.2e}', flush=True)
else:
    groups = np.array([s if s else u['id'] for s, u in zip(src, U)])
    audit = np.array([i for i in range(len(U)) if pool[i] != 'TRAIN'])
    trainpool = np.array([i for i in range(len(U)) if pool[i] == 'TRAIN'])
    reps = sorted({int(k.split('|')[1]) for k in z.files})
    for rep in reps:
        ug = np.unique(groups[audit])
        perm = dict(zip(ug, np.random.RandomState(100 + rep).permutation(len(ug))))
        folds = list(GroupKFold(5).split(audit, groups=[perm[g] for g in groups[audit]]))
        for D in DETS:
            t0 = time.time()
            S = []; T5 = []; T1 = []
            for k, (a, b) in enumerate(folds):
                tr = np.concatenate([audit[a], trainpool])
                te = audit[b]
                m = fit(D, tr)
                chk = te[:15]
                dev = np.max(np.abs(m.score([texts[i] for i in chk]) - z[f'{D.name}|{rep}|s'][chk]))
                maxdev = max(maxdev, float(dev))
                S.append(m.score(xt)); T5.append(float(z[f'{D.name}|{rep}|t5u'][te[0]])); T1.append(float(z[f'{D.name}|{rep}|t1u'][te[0]]))
            # each expert script is scored by every fold model; its flag rate averages over folds
            out[(D.name, rep)] = dict(s=np.array(S, dtype=np.float32), t5=np.array(T5), t1=np.array(T1))
            print(REGIME, rep, D.name, f'{time.time() - t0:.0f}s', flush=True)
print('max |refit - stored| score deviation:', maxdev)
np.savez_compressed(f'results/scores_extra_{REGIME}.npz', maxdev=maxdev,
                    **{f'{d}|{r}|{k}': v for (d, r), dd in out.items() for k, v in dd.items()})
print('done extra', REGIME)
