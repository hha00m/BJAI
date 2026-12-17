"""Out-of-vocabulary token share of the PPL language model by comment language."""
import json, numpy as np, detectors as D
lm = D.PPL.build(); V = lm['V']
var = {}
for l in open('work/variants.jsonl', encoding='utf-8'):
    r = json.loads(l)
    if r['tf'] in ('cmt_en', 'cmt_pt', 'cmt_zh', 'cmt_ar'):
        var.setdefault(r['tf'], []).append(r['code'])
out = {tf: float(np.mean([np.mean([x not in V for x in D.lm_tokens(c)]) for c in codes])) for tf, codes in var.items()}
json.dump(out, open('results/ppl_oov.json', 'w'), indent=1); print(out)
