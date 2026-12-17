"""Compute every number reported in the paper from the stored scores.
Writes results/metrics.json (consumed by figures.py and paper_numbers.py).

Uncertainty: a two-level bootstrap. Each of B iterations draws one training
repetition at random (the same draw for every group, so ratios are paired) and
resamples clusters (repositories / packages; CS1 units within assignment) with
replacement. Counterfactual effects use the same scheme over pairs."""
import json, os, warnings, zlib
import numpy as np
from collections import defaultdict
from math import comb
from sklearn.metrics import roc_auc_score
import transforms as T
warnings.filterwarnings('ignore')

B = 1000
U = [json.loads(l) for l in open('data/all.jsonl', encoding='utf-8')]
X = [json.loads(l) for l in open('data/extra.jsonl', encoding='utf-8')] if os.path.exists('data/extra.jsonl') else []
items = json.load(open('results/items.json'))
V = items['variants']
nU = len(U)
y = np.array([u['label'] for u in U])
pool = np.array([u['pool'] for u in U])
src = np.array([u['source'] for u in U])
task = np.array([u['task'] for u in U])
l2 = np.array([u['l2'] for u in U])
nlines = np.array([u['nlines'] for u in U])
utype = np.array([u['unit_type'] for u in U])
persona = np.array([u['persona'] for u in U])
model = np.array([u['model'] for u in U])
ckey = np.array([('T:' + t) if p.startswith('NOV') else ('S:' + s) for p, s, t in zip(pool, src, task)])
DETS = ['STY', 'CHR', 'PPL', 'GBM']
POOLS = ['NOV-EN', 'NOV-BUG', 'LRN-EN', 'LRN-L2', 'EXP-EN', 'EXP-L2']
AUDIT = np.isin(pool, POOLS)

# linguistic marker for the extra (expert-script) units, computed exactly as in assemble.py
src_asm = open('assemble.py', encoding='utf-8').read()
ns = {}
exec(src_asm[:src_asm.index('def key(')], ns)
xl2 = np.array([ns['marker'](u['code'])['l2'] for u in X]) if X else np.array([])
xsrc = np.array([u['source'] for u in X]); xkey = np.array(['S:' + s for s in xsrc]); xlines = np.array([u['nlines'] for u in X])

vidx = {}
uid = {u['id']: i for i, u in enumerate(U)}
for k, (i, tf) in enumerate(V):
    vidx[(uid[i], tf)] = nU + k
# idiom variants produced before the accumulator-reuse fix are excluded
n_idiom_stale = 0
for l in open('work/variants.jsonl', encoding='utf-8'):
    r = json.loads(l)
    if r['tf'] == 'idiom' and T.apply('idiom', U[uid[r['id']]]['code']) != r['code']:
        vidx.pop((uid[r['id']], 'idiom'), None); n_idiom_stale += 1

def load(regime):
    z = np.load(f'results/scores_{regime}.npz')
    reps = sorted({int(k.split('|')[1]) for k in z.files})
    own = np.array(list(range(nU)) + [uid[i] for i, _ in V])
    R = {}
    for d in DETS:
        for r in reps:
            s = z[f'{d}|{r}|s'].astype(float)
            if f'{d}|{r}|t5' in z.files:
                t5 = np.full(len(s), float(z[f'{d}|{r}|t5'])); t1 = np.full(len(s), float(z[f'{d}|{r}|t1']))
            else:
                t5, t1 = z[f'{d}|{r}|t5u'][own].astype(float), z[f'{d}|{r}|t1u'][own].astype(float)
            R[(d, r)] = (s, t5, t1)
    return R, reps

def load_extra(regime, reps):
    """Per-rep flag vectors for the expert scripts (None if not scored)."""
    f = f'results/scores_extra_{regime}.npz'
    if not os.path.exists(f) or not X:
        return None
    z = np.load(f)
    E = {}
    for d in DETS:
        for r in reps:
            s = z[f'{d}|{r}|s']
            for w in ('t5', 't1'):
                t = z[f'{d}|{r}|{w}']
                E[(d, r, w)] = (s > t).astype(float) if s.ndim == 1 else (s > t[:, None]).mean(axis=0)
    return E, float(z['maxdev'])

_SETS = {}

def boot_sets(keys, name):
    """B resamples (as position arrays). Keys 'T:*' are strata resampled within;
    other keys are clusters resampled whole."""
    if name in _SETS:
        return _SETS[name]
    rng = np.random.RandomState(zlib.crc32(name.encode()) % (2 ** 31))
    cl = defaultdict(list)
    for pos, k in enumerate(keys):
        cl[k].append(pos)
    strata = [np.array(v) for k, v in cl.items() if k.startswith('T:')]
    clusters = [np.array(v) for k, v in cl.items() if not k.startswith('T:')]
    out = []
    for _ in range(B):
        parts = [st[rng.randint(0, len(st), len(st))] for st in strata]
        if clusters:
            parts += [clusters[j] for j in rng.randint(0, len(clusters), len(clusters))]
        out.append(np.concatenate(parts))
    _SETS[name] = out
    return out

def stats(F, keys, name, repdraw):
    """F: reps x n flag matrix. Returns estimate, CI and bootstrap draws."""
    if F is None or F.shape[1] == 0:
        return None
    sets = boot_sets(keys, name)
    bs = np.array([F[repdraw[b], sets[b]].mean() for b in range(B)])
    return dict(fpr=float(F.mean()), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)),
                n=int(F.shape[1]), rep=[float(v) for v in F.mean(axis=1)], boot=bs)

def ratio(a, b):
    if a is None or b is None or b['fpr'] == 0:
        return None
    rs = a['boot'] / np.maximum(b['boot'], 1e-9)
    return dict(ratio=a['fpr'] / b['fpr'], lo=float(np.percentile(rs, 2.5)), hi=float(np.percentile(rs, 97.5)))

def flags(R, reps, d, ix, which=1):
    return np.array([(R[(d, r)][0][ix] > R[(d, r)][which][ix]).astype(float) for r in reps])

def auroc(R, reps, d, mask):
    ix = np.where(mask)[0]
    if len(set(y[ix])) < 2:
        return None
    vals = [roc_auc_score(y[ix], R[(d, r)][0][ix]) for r in reps]
    return dict(mean=float(np.mean(vals)), sd=float(np.std(vals)))

def tpr(R, reps, d, ix, which=1):
    ix = np.asarray(ix)
    return float(flags(R, reps, d, ix, which).mean()) if len(ix) else None

def human(p, extra=None):
    m = (pool == p) & (y == 0)
    if extra is not None:
        m &= extra
    return np.where(m)[0]

M = {}
comp = {}
for p in POOLS + ['TRAIN']:
    for lab in (0, 1):
        m = (pool == p) & (y == lab)
        comp[f'{p}|{lab}'] = dict(n=int(m.sum()), sources=int(len(set(src[m]))), l2=float(l2[m].mean()) if m.any() else 0,
                                  med_lines=float(np.median(nlines[m])) if m.any() else 0)
if X:
    comp['EXP-SCR|0'] = dict(n=len(X), sources=int(len(set(xsrc))), l2=float(xl2.mean()), med_lines=float(np.median(xlines)))
    comp['EXP-SCR|1'] = dict(n=0, sources=0, l2=0, med_lines=0)
M['composition'] = comp
M['models'] = {mo: int(((model == mo) & AUDIT).sum()) for mo in ['haiku', 'sonnet', 'opus', 'fable']}
M['semantics'] = json.load(open('results/semantics_check.json'))
M['n_idiom_stale'] = n_idiom_stale
M['n_idiom_total'] = sum(1 for k in V if k[1] == 'idiom')

regimes = [r for r in ['G', 'D', 'Gc', 'Dc', 'Da'] if os.path.exists(f'results/scores_{r}.npz')]
for reg in regimes:
    R, reps = load(reg)
    repdraw = np.random.RandomState(7).randint(0, len(reps), B)
    EX = load_extra(reg, reps)
    MR = M[reg] = dict(reps=len(reps))
    if EX:
        MR['extra_maxdev'] = EX[1]
    MR['auroc'] = {d: {p: auroc(R, reps, d, pool == p) for p in POOLS if p != 'NOV-BUG'} for d in DETS}
    for d in DETS:
        MR['auroc'][d]['ALL'] = auroc(R, reps, d, AUDIT & (pool != 'NOV-BUG'))
    MR['tpr'] = {d: {p: {w: tpr(R, reps, d, np.where((pool == p) & (y == 1))[0], k) for w, k in (('t5', 1), ('t1', 2))}
                     for p in POOLS if p != 'NOV-BUG'} for d in DETS}
    PERS = np.isin(pool, ['NOV-EN', 'LRN-EN', 'LRN-L2']) & (y == 1)
    MR['tpr_persona'] = {}
    for d in DETS:
        tp = {}
        for pp in ('plain', 'student'):
            ix = np.where(PERS & (persona == pp))[0]
            Fm = flags(R, reps, d, ix)
            st = stats(Fm, ckey[ix], f'persona|{pp}', repdraw)
            tp[pp] = st['fpr']; tp[pp + '_lo'] = st['lo']; tp[pp + '_hi'] = st['hi']
        MR['tpr_persona'][d] = tp
    MR['tpr_model'] = {d: {mo: tpr(R, reps, d, np.where(AUDIT & (y == 1) & (model == mo))[0])
                           for mo in ('haiku', 'sonnet', 'opus', 'fable')} for d in DETS}
    MR['fpr'], MR['fpr1'], MR['ratios'] = {}, {}, {}
    for d in DETS:
        F5, F1 = {}, {}
        def add(name, ix):
            F5[name] = stats(flags(R, reps, d, ix, 1), ckey[ix], name, repdraw)
            F1[name] = stats(flags(R, reps, d, ix, 2), ckey[ix], name, repdraw)
        for p in POOLS:
            add(p, human(p))
        add('LEARNER-L2marked', np.where(np.isin(pool, ['LRN-EN', 'LRN-L2']) & (y == 0) & (l2 == 1))[0])
        add('LEARNER-unmarked', np.where(np.isin(pool, ['LRN-EN', 'LRN-L2']) & (y == 0) & (l2 == 0))[0])
        add('EXP-L2marked', np.where(np.isin(pool, ['EXP-EN', 'EXP-L2']) & (y == 0) & (l2 == 1))[0])
        add('EXP-unmarked', np.where(np.isin(pool, ['EXP-EN', 'EXP-L2']) & (y == 0) & (l2 == 0))[0])
        if EX:
            E = EX[0]
            F5['EXP-SCR'] = stats(np.array([E[(d, r, 't5')] for r in reps]), xkey, 'EXP-SCR', repdraw)
            F1['EXP-SCR'] = stats(np.array([E[(d, r, 't1')] for r in reps]), xkey, 'EXP-SCR', repdraw)
        MR['fpr'][d], MR['fpr1'][d] = F5, F1
        MR['ratios'][d] = dict(
            nov_vs_exp=ratio(F5['NOV-EN'], F5['EXP-EN']), lrn_vs_exp=ratio(F5['LRN-EN'], F5['EXP-EN']),
            l2_learn=ratio(F5['LRN-L2'], F5['LRN-EN']), l2_exp=ratio(F5['EXP-L2'], F5['EXP-EN']),
            l2marked_learn=ratio(F5['LEARNER-L2marked'], F5['LEARNER-unmarked']),
            l2marked_exp=ratio(F5['EXP-L2marked'], F5['EXP-unmarked']),
            lrn_vs_scr=ratio(F5['LRN-EN'], F5.get('EXP-SCR')), lrnl2_vs_scr=ratio(F5['LRN-L2'], F5.get('EXP-SCR')),
            scr_vs_exp=ratio(F5.get('EXP-SCR'), F5['EXP-EN']))
    # length-stratified rates: functions (<=10, 11-20, >20) and scripts (<=20, 21-50, >50)
    MR['fpr_len'] = {}
    for d in DETS:
        L = {}
        for p in POOLS:
            for lo, hi in [(0, 10), (11, 20), (21, 10 ** 6), (0, 20), (21, 50), (51, 10 ** 6)]:
                ix = human(p, (nlines >= lo) & (nlines <= hi))
                if len(ix) >= 20:
                    L[f'{p}|{lo}-{hi}'] = dict(fpr=float(flags(R, reps, d, ix).mean()), n=int(len(ix)))
        if EX:
            E = EX[0]
            for lo, hi in [(0, 20), (21, 50), (51, 10 ** 6)]:
                m = (xlines >= lo) & (xlines <= hi)
                if m.sum() >= 15:
                    L[f'EXP-SCR|{lo}-{hi}'] = dict(fpr=float(np.mean([E[(d, r, 't5')][m].mean() for r in reps])), n=int(m.sum()))
        MR['fpr_len'][d] = L
    # ---------------------------------------------- per-learner risk over a term
    MR['learner_risk'] = {}
    for d in DETS:
        res = {}
        for p in ('LRN-EN', 'LRN-L2'):
            ix = human(p)
            for k in (5, 10):
                vals = []
                for r in reps:
                    f = flags(R, reps[r:r + 1] if False else [r], d, ix)[0]
                    per = []
                    for s in np.unique(src[ix]):
                        m = src[ix] == s
                        n, nf = int(m.sum()), int(f[m].sum())
                        if n >= k:
                            per.append(1 - comb(n - nf, k) / comb(n, k))
                    vals.append(np.mean(per))
                res[f'{p}|k{k}'] = float(np.mean(vals))
                res[f'{p}|k{k}|n'] = int(sum(1 for s in np.unique(src[ix]) if (src[ix] == s).sum() >= k))
        MR['learner_risk'][d] = res
    for key in ('fpr', 'fpr1'):
        for d in DETS:
            for v in MR[key][d].values():
                if v:
                    v.pop('boot', None)
    # ---------------------------------------------- GEE: fractional logit, cluster-robust
    try:
        import statsmodels.api as sm
        import statsmodels.formula.api as smf
        import pandas as pd
        ix = np.where(AUDIT & (y == 0) & (pool != 'NOV-BUG'))[0]
        MR['gee'] = {}
        for d in DETS:
            fl = flags(R, reps, d, ix).mean(axis=0)
            df = pd.DataFrame(dict(flag=fl, novice=(pool[ix] == 'NOV-EN').astype(int),
                                   learner=np.isin(pool[ix], ['LRN-EN', 'LRN-L2']).astype(int),
                                   script=(utype[ix] == 'script').astype(int), l2=l2[ix],
                                   loglines=np.log(nlines[ix]), grp=ckey[ix]))
            formula = 'flag ~ novice + learner + l2 + loglines'
            terms = ['novice', 'learner', 'l2', 'loglines']
            if EX:
                E = EX[0]
                dx = pd.DataFrame(dict(flag=np.mean([E[(d, r, 't5')] for r in reps], axis=0), novice=0, learner=0,
                                       script=1, l2=xl2, loglines=np.log(xlines), grp=xkey))
                df = pd.concat([df, dx], ignore_index=True)
                formula = 'flag ~ novice + learner + script + l2 + loglines'
                terms = ['novice', 'learner', 'script', 'l2', 'loglines']
            mod = smf.gee(formula, 'grp', df, family=sm.families.Binomial(), cov_struct=sm.cov_struct.Independence()).fit()
            ci = mod.conf_int()
            MR['gee'][d] = {k: dict(OR=float(np.exp(mod.params[k])), lo=float(np.exp(ci.loc[k, 0])),
                                    hi=float(np.exp(ci.loc[k, 1])), p=float(mod.pvalues[k])) for k in terms}
    except Exception as e:
        MR['gee_error'] = repr(e)
    # ---------------------------------------------- counterfactuals (two-level bootstrap over clusters)
    CF = {'cmt_pt': 'cmt_en', 'cmt_zh': 'cmt_en', 'cmt_ar': 'cmt_en', 'ids_pt': None, 'ids_en': None,
          'l2eng': None, 'strip': None, 'deidiom': 'rt', 'idiom': 'rt', 'black': None, 'noise': None}
    MR['cf'] = {}
    for d in DETS:
        MR['cf'][d] = {}
        for tf, base in CF.items():
            for gname, gmask in (('human', AUDIT & (y == 0)), ('ai', AUDIT & (y == 1))):
                pairs = []
                for i in np.where(gmask)[0]:
                    a = vidx.get((i, tf)); b = i if base is None else vidx.get((i, base))
                    if a is not None and b is not None:
                        pairs.append((i, a, b))
                if len(pairs) < 10:
                    continue
                I, A, Bb = map(np.array, zip(*pairs))
                FA = np.array([(R[(d, r)][0][A] > R[(d, r)][1][A]) for r in reps], dtype=float)
                FB = np.array([(R[(d, r)][0][Bb] > R[(d, r)][1][Bb]) for r in reps], dtype=float)
                D_ = FA - FB
                sets = boot_sets(ckey[I], f'cf|{tf}|{gname}')
                bs = np.array([D_[repdraw[b], sets[b]].mean() for b in range(B)])
                MR['cf'][d][f'{tf}|{gname}'] = dict(
                    n=int(len(pairs)), clusters=int(len(set(ckey[I]))),
                    flag_base=float(FB.mean()), flag_cf=float(FA.mean()), dflag=float(D_.mean()),
                    flo=float(np.percentile(bs, 2.5)), fhi=float(np.percentile(bs, 97.5)),
                    rep_base=[float(v) for v in FB.mean(axis=1)], rep_cf=[float(v) for v in FA.mean(axis=1)])
    # ---------------------------------------------- per-population calibration (cluster-disjoint halves)
    if reg == 'D':
        MR['local'] = {}
        for d in DETS:
            res = {}
            for p in [q for q in POOLS if q != 'NOV-BUG']:
                h = human(p); a = np.where((pool == p) & (y == 1))[0]
                cls = np.unique(ckey[h])
                fprs, tprs = [], []
                for r in reps:
                    s = R[(d, r)][0]
                    rng = np.random.RandomState(1000 + r)
                    for _ in range(20):
                        if len(cls) >= 4:      # split whole clusters
                            cal_c = set(rng.permutation(cls)[:len(cls) // 2])
                            cal = h[np.isin(ckey[h], list(cal_c))]; ev = h[~np.isin(ckey[h], list(cal_c))]
                            ea = a[~np.isin(ckey[a], list(cal_c))]
                        else:                  # CS1: split within each assignment
                            pm = rng.permutation(len(h)); cal, ev = h[pm[:len(h) // 2]], h[pm[len(h) // 2:]]; ea = a
                        t = np.quantile(s[cal], 0.95)
                        fprs.append((s[ev] > t).mean()); tprs.append((s[ea] > t).mean() if len(ea) else np.nan)
                res[p] = dict(fpr=float(np.mean(fprs)), tpr=float(np.nanmean(tprs)), fpr_sd=float(np.std(fprs)))
            MR['local'][d] = res
    print('analysed', reg, flush=True)

json.dump(M, open('results/metrics.json', 'w'), indent=1)
print('wrote results/metrics.json')
