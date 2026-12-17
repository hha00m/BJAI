"""Flatten results/metrics.json (and corpus files) into named, formatted numbers
for the manuscript. Every number quoted in the prose is a key in N."""
import json, collections
import numpy as np

M = json.load(open('results/metrics.json'))
U = [json.loads(l) for l in open('data/all.jsonl', encoding='utf-8')]
DETS = ['STY', 'CHR', 'PPL', 'GBM']
POOLS = ['NOV-EN', 'NOV-BUG', 'LRN-EN', 'LRN-L2', 'EXP-EN', 'EXP-L2']
N = {}

def pct(x, k=1):
    return f'{100 * x:.{k}f}'

def f2(x):
    return f'{x:.2f}'

# ------------------------------------------------ corpus
C = M['composition']
N['n_units'] = f"{sum(v['n'] for v in C.values()):,}"
N['n_human'] = f"{sum(v['n'] for k, v in C.items() if k.endswith('|0') and not k.startswith('EXP-SCR')):,}"
N['n_ai'] = f"{sum(v['n'] for k, v in C.items() if k.endswith('|1')):,}"
N['n_human_audit'] = f"{sum(v['n'] for k, v in C.items() if k.endswith('|0') and not k.startswith('TRAIN') and not k.startswith('EXP-SCR')):,}"
N['n_ai_audit'] = f"{sum(v['n'] for k, v in C.items() if k.endswith('|1') and not k.startswith('TRAIN')):,}"
for p in POOLS + ['TRAIN'] + (['EXP-SCR'] if 'EXP-SCR|0' in C else []):
    k = p.replace('-', '')
    N[f'n_{k}_h'] = f"{C[p + '|0']['n']:,}"
    N[f'n_{k}_a'] = f"{C[p + '|1']['n']:,}"
    N[f'src_{k}'] = str(C[p + '|0']['sources'])
    N[f'l2_{k}_h'] = pct(C[p + '|0']['l2'], 0)
    N[f'l2_{k}_a'] = pct(C[p + '|1']['l2'], 0) if C[p + '|1']['n'] else '–'
    N[f'med_{k}_h'] = f"{C[p + '|0']['med_lines']:.0f}"
    N[f'med_{k}_a'] = f"{C[p + '|1']['med_lines']:.0f}" if C[p + '|1']['n'] else '–'
for m, v in M['models'].items():
    N[f'n_model_{m}'] = str(v)
lrn_l2_owners = len({u['source'] for u in U if u['pool'] == 'LRN-L2' and u['label'] == 0})
N['lrn_l2_repos'] = str(lrn_l2_owners)
N['lrn_en_repos'] = N['src_LRNEN']
gen = json.load(open('work/gen_items.json', encoding='utf-8'))
N['n_gen_requests'] = f'{len(gen):,}'
N['n_descr'] = f"{sum(1 for g in gen if g['src_id']):,}"
langs = collections.Counter(g['lang'] for g in gen if g['src_id'] and g['pool'] in ('LRN-L2', 'EXP-L2'))
N['n_desc_langs'] = str(len(langs))
N['n_ai_dropped_dup'] = '213'
N['n_ai_dropped_parse'] = '15'
N['n_ai_dropped_missing'] = '1'
N['n_idiom_stale'] = str(M['n_idiom_stale']); N['n_idiom_total'] = str(M['n_idiom_total'])
N['extra_maxdev_G'] = f"{M['G'].get('extra_maxdev', 0):.2f}"
N['n_human_all'] = f"{int(N['n_human_audit'].replace(',', '')) + C.get('EXP-SCR|0', {}).get('n', 0):,}"

# ------------------------------------------------ semantics / applicability
S = M['semantics']
tot_a = sum(v['applied'] for v in S.values()); tot_p = sum(v['preserved'] for v in S.values())
N['sem_applied'] = f'{tot_a:,}'
N['sem_preserved'] = f'{tot_p:,}'
N['sem_rate'] = pct(tot_p / tot_a, 1)
for t, v in S.items():
    N[f'sem_{t}'] = f"{v['preserved']}/{v['applied']}"
appl = collections.Counter(); base = collections.Counter()
ids = {u['id']: u for u in U}
for u in U:
    if u['pool'] != 'TRAIN':
        base[u['pool']] += 1
for l in open('work/variants.jsonl', encoding='utf-8'):
    r = json.loads(l)
    appl[(r['tf'], ids[r['id']]['pool'])] += 1
for t in ['strip', 'cmt_en', 'l2eng', 'ids_pt', 'ids_en', 'rt', 'deidiom', 'idiom', 'black', 'noise']:
    tot = sum(appl[(t, p)] for p in POOLS)
    N[f'app_{t}'] = pct(tot / sum(base[p] for p in POOLS), 0)
N['n_variants'] = f"{sum(appl.values()):,}"

# ------------------------------------------------ performance / fairness
for reg in ['G', 'D', 'Gc', 'Dc', 'Da']:
    if reg not in M:
        continue
    R = M[reg]
    N[f'{reg}_reps'] = str(R['reps'])
    for d in DETS:
        for p, v in R['auroc'][d].items():
            if v:
                N[f'{reg}_auc_{d}_{p.replace("-", "")}'] = f"{v['mean']:.2f}"
        for p, v in R['tpr'][d].items():
            N[f'{reg}_tpr_{d}_{p.replace("-", "")}'] = pct(v['t5'], 0)
            N[f'{reg}_tpr1_{d}_{p.replace("-", "")}'] = pct(v['t1'], 0)
        N[f'{reg}_tprmean_{d}'] = pct(np.mean([R['tpr'][d][p]['t5'] for p in ['NOV-EN', 'LRN-EN', 'LRN-L2', 'EXP-EN', 'EXP-L2']]), 0)
        for p, v in R['fpr'][d].items():
            if v:
                k = p.replace('-', '').replace('|', '_').replace('=', '')
                N[f'{reg}_fpr_{d}_{k}'] = pct(v['fpr'])
                N[f'{reg}_fpr_{d}_{k}_ci'] = f"[{pct(v['lo'])}, {pct(v['hi'])}]"
        for p, v in R['fpr1'][d].items():
            if v:
                N[f'{reg}_fpr1_{d}_{p.replace("-", "")}'] = pct(v['fpr'])
        for k, v in R['ratios'][d].items():
            if v:
                N[f'{reg}_rat_{d}_{k}'] = f2(v['ratio'])
                N[f'{reg}_rat_{d}_{k}_ci'] = f"[{f2(v['lo'])}, {f2(v['hi'])}]"
        g5 = [R['fpr'][d][p]['fpr'] for p in ['NOV-EN', 'LRN-EN', 'LRN-L2', 'EXP-EN', 'EXP-L2']]
        N[f'{reg}_gap_{d}'] = pct(max(g5) - min(g5))
        N[f'{reg}_maxfpr_{d}'] = pct(max(g5))
        N[f'{reg}_minfpr_{d}'] = pct(min(g5))
        if 'gee' in R and d in R['gee']:
            for k, v in R['gee'][d].items():
                N[f'{reg}_or_{d}_{k}'] = f2(v['OR'])
                N[f'{reg}_or_{d}_{k}_ci'] = f"[{f2(v['lo'])}, {f2(v['hi'])}]"
                N[f'{reg}_or_{d}_{k}_p'] = ('< .001' if v['p'] < 0.001 else f"= {v['p']:.3f}".replace('0.', '.'))
        for k, v in R['cf'][d].items():
            tf, grp = k.split('|')
            key = f'{reg}_cf_{d}_{tf}_{grp}'
            N[key + '_d'] = f"{100 * v['dflag']:+.1f}"
            N[key + '_ci'] = f"[{100 * v['flo']:+.1f}, {100 * v['fhi']:+.1f}]"
            N[key + '_b'] = pct(v['flag_base'])
            N[key + '_c'] = pct(v['flag_cf'])
            N[key + '_n'] = f"{v['n']:,}"
            if 'rep_cf' in v:
                N[key + '_repmin'] = pct(min(v['rep_cf']), 0)
                N[key + '_repmax'] = pct(max(v['rep_cf']), 0)
                N[key + '_nup'] = str(sum(1 for a, b in zip(v['rep_cf'], v['rep_base']) if a > b))
        if reg == 'D' and 'local' in R:
            L = R['local'][d]
            N[f'loc_{d}_fprmin'] = pct(min(v['fpr'] for v in L.values()))
            N[f'loc_{d}_fprmax'] = pct(max(v['fpr'] for v in L.values()))
            N[f'loc_{d}_tprmean'] = pct(np.mean([v['tpr'] for v in L.values()]), 0)
            for p, v in L.items():
                N[f'loc_{d}_tpr_{p.replace("-", "")}'] = pct(v['tpr'], 0)
            N[f'loc_{d}_gap'] = pct(max(v['fpr'] for v in L.values()) - min(v['fpr'] for v in L.values()))
            L2_ = {p: v for p, v in L.items() if p != 'NOV-EN'}
            N[f'loc_{d}_fprmin_x'] = pct(min(v['fpr'] for v in L2_.values()))
            N[f'loc_{d}_fprmax_x'] = pct(max(v['fpr'] for v in L2_.values()))
            N[f'loc_{d}_fpr_NOVEN'] = pct(L['NOV-EN']['fpr'])
    for d in DETS:
        for k, v in R.get('learner_risk', {}).get(d, {}).items():
            p_, kk = k.split('|')[0].replace('-', ''), k.split('|')[1]
            if k.endswith('|n'):
                N[f'{reg}_riskn_{d}_{p_}_{kk}'] = str(v)
            else:
                N[f'{reg}_risk_{d}_{p_}_{kk}'] = pct(v, 0)
        tp = R['tpr_persona'][d]
        N[f'{reg}_tpr_{d}_plain'] = pct(tp['plain'], 0); N[f'{reg}_tpr_{d}_student'] = pct(tp['student'], 0)
        for m, v in R['tpr_model'][d].items():
            N[f'{reg}_tpr_{d}_{m}'] = pct(v, 0)
    if 'fpr_len' in R:
        for d in DETS:
            for k, v in R['fpr_len'][d].items():
                p, b = k.split('|')
                lo_, hi_ = b.split('-')
                N[f'{reg}_len_{d}_{p.replace("-", "")}_{lo_}_{"inf" if hi_ == "1000000" else hi_}'] = pct(v['fpr'])
                N[f'{reg}_lenn_{d}_{p.replace("-", "")}_{lo_}_{"inf" if hi_ == "1000000" else hi_}'] = str(v['n'])

if __name__ == '__main__':
    json.dump(N, open('results/paper_numbers.json', 'w'), indent=0)
    print(len(N), 'numbers')

# ------------------------------------------------ positive predictive value of a flag
def ppv(tpr, fpr, prev):
    return prev * tpr / (prev * tpr + (1 - prev) * fpr) if (prev * tpr + (1 - prev) * fpr) > 0 else float('nan')

for reg in ['G', 'D', 'Da']:
    R = M[reg]
    for d in DETS:
        for p in ['NOV-EN', 'LRN-EN', 'LRN-L2', 'EXP-EN', 'EXP-L2']:
            t = R['tpr'][d][p]['t5']; f = R['fpr'][d][p]['fpr']
            for prev in (0.1, 0.3):
                N[f'{reg}_ppv{int(prev*100)}_{d}_{p.replace("-", "")}'] = pct(ppv(t, f, prev), 0)
for reg in ['G', 'D']:
    for p in ['LRNEN', 'LRNL2', 'NOVEN']:
        vals = [int(N[f'{reg}_ppv10_{d}_{p}']) for d in DETS]
        N[f'{reg}_ppv10max_{p}'] = str(max(vals)); N[f'{reg}_ppv10min_{p}'] = str(min(vals))
    for k in ('k5', 'k10'):
        vals = [int(N[f'{reg}_risk_{d}_LRNEN_{k}']) for d in DETS]
        N[f'{reg}_riskmax_LRNEN_{k}'] = str(max(vals)); N[f'{reg}_riskmin_LRNEN_{k}'] = str(min(vals))
        vals3 = [int(N[f'{reg}_risk_{d}_LRNEN_{k}']) for d in ('STY', 'CHR', 'GBM')]
        N[f'{reg}_risk3max_LRNEN_{k}'] = str(max(vals3)); N[f'{reg}_risk3min_LRNEN_{k}'] = str(min(vals3))
if __name__ == '__main__':
    json.dump(N, open('results/paper_numbers.json', 'w'), indent=0)
    print(len(N), 'numbers (with PPV)')
import os as _os
if _os.path.exists('results/ppl_oov.json'):
    for k, v in json.load(open('results/ppl_oov.json')).items():
        N[f'oov_{k}'] = pct(v)
    if __name__ == '__main__':
        json.dump(N, open('results/paper_numbers.json', 'w'), indent=0)
if _os.path.exists('results/sty_nonascii.json'):
    _w = json.load(open('results/sty_nonascii.json'))
    N['sty_w_pos'] = str(sum(1 for v in _w['weight'] if v > 0))
    N['sty_w_neg'] = str(sum(1 for v in _w['weight'] if v < 0))
    N['sty_nz_min'] = pct(min(_w['nonzero_share'])); N['sty_nz_max'] = pct(max(_w['nonzero_share']))
for _reg in ('G', 'D'):
    for _d in DETS:
        _tp = M[_reg]['tpr_persona'][_d]
        for _pp in ('plain', 'student'):
            N[f'{_reg}_tpr_{_d}_{_pp}'] = pct(_tp[_pp], 0)
            N[f'{_reg}_tpr_{_d}_{_pp}_ci'] = f"[{pct(_tp[_pp + '_lo'], 0)}, {pct(_tp[_pp + '_hi'], 0)}]"
# expert scripts: per-run range under generic training
for _d in DETS:
    _v = M['G']['fpr'][_d].get('EXP-SCR')
    if _v:
        N[f'G_scr_runmin_{_d}'] = pct(min(_v['rep']), 0); N[f'G_scr_runmax_{_d}'] = pct(max(_v['rep']), 0)
N['loc_n_cal_tasks'] = '2'
if __name__ == '__main__':
    json.dump(N, open('results/paper_numbers.json', 'w'), indent=0)
