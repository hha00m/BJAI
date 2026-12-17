"""Re-derive headline numbers directly from the raw score files, without
analyze.py, and compare with results/paper_numbers.json."""
import json
from math import comb
import numpy as np

N = json.load(open('results/paper_numbers.json'))
U = [json.loads(l) for l in open('data/all.jsonl', encoding='utf-8')]
items = json.load(open('results/items.json'))
nU = len(U)
uid = {u['id']: i for i, u in enumerate(U)}
own = np.array(list(range(nU)) + [uid[i] for i, _ in items['variants']])
vix = {(uid[i], t): nU + k for k, (i, t) in enumerate(items['variants'])}
pool = np.array([u['pool'] for u in U]); y = np.array([u['label'] for u in U]); src = np.array([u['source'] for u in U])
checks = []

def thr(z, d, r, n):
    if f'{d}|{r}|t5' in z.files:
        return np.full(n, float(z[f'{d}|{r}|t5']))
    return z[f'{d}|{r}|t5u'][own[:n]]

def reps(z, d):
    return sorted({int(k.split('|')[1]) for k in z.files if k.startswith(d + '|')})

def fpr(reg, d, p):
    z = np.load(f'results/scores_{reg}.npz')
    ix = np.where((pool == p) & (y == 0))[0]
    return 100 * np.mean([(z[f'{d}|{r}|s'][ix] > thr(z, d, r, len(z[f'{d}|{r}|s']))[ix]).mean() for r in reps(z, d)])

def cf(reg, d, tf, base=None):
    z = np.load(f'results/scores_{reg}.npz')
    H = [i for i in range(nU) if pool[i] in ('NOV-EN', 'NOV-BUG', 'LRN-EN', 'LRN-L2', 'EXP-EN', 'EXP-L2') and y[i] == 0]
    pr = [(vix[(i, tf)], i if base is None else vix.get((i, base))) for i in H if (i, tf) in vix]
    pr = [(a, b) for a, b in pr if b is not None]
    A, B = map(np.array, zip(*pr))
    out = []
    for r in reps(z, d):
        s = z[f'{d}|{r}|s']; t = thr(z, d, r, len(s))
        out.append((s[A] > t[A]).mean() - (s[B] > t[B]).mean())
    return 100 * np.mean(out)

def risk(reg, d, p, k):
    z = np.load(f'results/scores_{reg}.npz')
    ix = np.where((pool == p) & (y == 0))[0]
    vals = []
    for r in reps(z, d):
        s = z[f'{d}|{r}|s']; f = s[ix] > thr(z, d, r, len(s))[ix]
        per = [1 - comb(int((src[ix] == g).sum()) - int(f[src[ix] == g].sum()), k) / comb(int((src[ix] == g).sum()), k)
               for g in np.unique(src[ix]) if (src[ix] == g).sum() >= k]
        vals.append(np.mean(per))
    return 100 * np.mean(vals)

def scr(reg, d):
    z = np.load(f'results/scores_extra_{reg}.npz')
    v = []
    for r in reps(z, d):
        s, t = z[f'{d}|{r}|s'], z[f'{d}|{r}|t5']
        v.append((s > t).mean() if s.ndim == 1 else (s > t[:, None]).mean())
    return 100 * np.mean(v)

def chk(key, val, tol=0.051):
    stored = float(N[key].replace('−', '-').replace('+', ''))
    checks.append((key, stored, round(val, 2), abs(stored - val) <= tol + 1e-9))

for reg in ('G', 'D'):
    for d in ('STY', 'CHR', 'PPL', 'GBM'):
        for p in ('NOV-EN', 'LRN-EN', 'LRN-L2', 'EXP-EN', 'EXP-L2'):
            chk(f'{reg}_fpr_{d}_{p.replace("-", "")}', fpr(reg, d, p))
        chk(f'{reg}_fpr_{d}_EXPSCR', scr(reg, d))
        chk(f'{reg}_risk_{d}_LRNEN_k10', risk(reg, d, 'LRN-EN', 10), tol=0.51)
chk('D_cf_GBM_strip_human_d', cf('D', 'GBM', 'strip'))
chk('D_cf_GBM_black_human_d', cf('D', 'GBM', 'black'))
chk('D_cf_STY_cmt_ar_human_d', cf('D', 'STY', 'cmt_ar', 'cmt_en'))
chk('G_cf_STY_cmt_ar_human_d', cf('G', 'STY', 'cmt_ar', 'cmt_en'))
chk('Da_cf_GBM_strip_human_d', cf('Da', 'GBM', 'strip'))
ok = sum(c[3] for c in checks)
for c in checks:
    if not c[3]:
        print('MISMATCH', c)
print(f'{ok}/{len(checks)} re-derived numbers match')
json.dump(dict(passed=int(ok), total=len(checks), checks=[[a, float(b), float(c), bool(d)] for a, b, c, d in checks]), open('results/verify_claims.json', 'w'), indent=1)
