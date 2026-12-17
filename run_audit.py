"""Train detectors under two regimes, set deployment thresholds, and score every
audit unit and every counterfactual variant.

Regime G (generic / off-the-shelf): train only on the TRAIN pool (pre-2021
  English library code + LLM re-implementations), threshold at 5% / 1% FPR on
  human code from held-out TRAIN packages. Repeated over 5 package splits.
Regime D (in-domain): grouped 5-fold cross-fitting over all pools (TRAIN always
  in training); thresholds from out-of-fold scores of training-fold humans
  (inner 3-fold). Repeated over 3 fold assignments.
Mitigation variants:
  canon  - detectors trained and applied on comment-stripped text (strip rewrite)
Output: results/scores_<regime>.npz with per-(rep, detector) score arrays over
  the item index in results/items.json (originals then variants), plus thresholds.
"""
import json, os, sys, time
import numpy as np
from sklearn.model_selection import GroupKFold
import detectors as Dm
import transforms as T

REGIME = sys.argv[1]               # G | D | Gc | Dc (c = canonicalised input) | Da (augmented training)
CANON = REGIME.endswith('c')
AUG = REGIME == 'Da'
DETS = [Dm.STY, Dm.CHR, Dm.PPL, Dm.GBM]
os.makedirs('results', exist_ok=True)

U = [json.loads(l) for l in open('data/all.jsonl', encoding='utf-8')]
V = [json.loads(l) for l in open('work/variants.jsonl', encoding='utf-8')]
idx = {u['id']: i for i, u in enumerate(U)}

def canon(c):
    s = T.apply('strip', c)
    return s if s is not None else c

texts = [u['code'] for u in U] + [v['code'] for v in V]
owner = list(range(len(U))) + [idx[v['id']] for v in V]   # which unit each item belongs to
if CANON:
    t0 = time.time()
    texts = [canon(c) for c in texts]
    print('canonicalised in', round(time.time() - t0), 's', flush=True)
json.dump(dict(units=[u['id'] for u in U], variants=[[v['id'], v['tf']] for v in V]), open('results/items.json', 'w'))

y = np.array([u['label'] for u in U])
pool = np.array([u['pool'] for u in U])
src = np.array([u['source'] for u in U])
owner = np.array(owner)

AUG_TF = {'strip', 'cmt_en', 'cmt_pt', 'cmt_zh', 'cmt_ar', 'ids_pt', 'ids_en', 'l2eng', 'black', 'noise', 'deidiom', 'idiom'}
vtf = np.array([''] * len(U) + [v['tf'] for v in V])

def fit_score(D, tr_idx, sc_items):
    tr_idx = np.asarray(tr_idx)
    if AUG and D is not Dm.PPL:
        trs = set(tr_idx.tolist())
        extra = [j for j in range(len(U), len(texts)) if owner[j] in trs and vtf[j] in AUG_TF]
        tr_idx = np.concatenate([tr_idx, np.array(extra, dtype=int)])
    d = D().fit([texts[i] for i in tr_idx], y[owner[tr_idx]])
    return d.score([texts[i] for i in sc_items])

def taus(h):
    return float(np.quantile(h, 0.95)), float(np.quantile(h, 0.99))

out = {}
if REGIME.startswith('G'):
    train_pk = sorted({s for s, p in zip(src, pool) if p == 'TRAIN' and s and '==' in s})
    all_items = np.arange(len(texts))
    for rep in range(5):
        rng = np.random.RandomState(rep)
        cal_pk = set(rng.choice(train_pk, 4, replace=False))
        tr = np.array([i for i in range(len(U)) if pool[i] == 'TRAIN' and src[i] not in cal_pk])
        cal_h = np.array([i for i in range(len(U)) if pool[i] == 'TRAIN' and src[i] in cal_pk and y[i] == 0])
        for D in DETS:
            t0 = time.time()
            if D is Dm.PPL and rep > 0 and ('PPL', 0) in out:   # PPL has no trainable part
                s = out[('PPL', 0)]['s']
            else:
                s = fit_score(D, tr, all_items)
            t5, t1 = taus(s[cal_h])
            out[(D.name, rep)] = dict(s=s.astype(np.float32), t5=t5, t1=t1, cal=cal_h)
            print(REGIME, rep, D.name, f'{time.time() - t0:.0f}s', flush=True)
else:
    groups = np.array([s if s else u['id'] for s, u in zip(src, U)])
    audit = np.array([i for i in range(len(U)) if pool[i] != 'TRAIN'])
    trainpool = np.array([i for i in range(len(U)) if pool[i] == 'TRAIN'])
    for rep in range(3 if REGIME == "D" else 2):
        ug = np.unique(groups[audit])
        perm = dict(zip(ug, np.random.RandomState(100 + rep).permutation(len(ug))))
        gk = GroupKFold(5)
        for D in DETS:
            t0 = time.time()
            s_all = np.full(len(texts), np.nan, dtype=np.float32)
            t5s = np.zeros(len(U)); t1s = np.zeros(len(U))
            for k, (a, b) in enumerate(gk.split(audit, groups=[perm[g] for g in groups[audit]])):
                tr = np.concatenate([audit[a], trainpool])
                te_units = set(audit[b].tolist())
                te_items = np.array([j for j in range(len(texts)) if owner[j] in te_units])
                # inner out-of-fold human scores for the threshold
                if D is Dm.PPL:
                    hs = fit_score(D, tr, tr[y[tr] == 0])
                else:
                    hs = []
                    ig = np.array([perm.get(g, -1) for g in groups[tr]])
                    for ia, ib in GroupKFold(3 if REGIME == "D" else 2).split(tr, groups=ig):
                        hb = tr[ib][y[tr[ib]] == 0]
                        hs.append(fit_score(D, tr[ia], hb))
                    hs = np.concatenate(hs)
                t5, t1 = taus(hs)
                s_all[te_items] = fit_score(D, tr, te_items)
                for i in te_units:
                    t5s[i], t1s[i] = t5, t1
            out[(D.name, rep)] = dict(s=s_all, t5u=t5s.astype(np.float32), t1u=t1s.astype(np.float32))
            print(REGIME, rep, D.name, f'{time.time() - t0:.0f}s', flush=True)

np.savez_compressed(f'results/scores_{REGIME}.npz',
                    **{f'{d}|{r}|{k}': v for (d, r), dd in out.items() for k, v in dd.items()})
print('done', REGIME)
