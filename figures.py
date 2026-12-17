"""Results figures, all drawn from results/metrics.json and the stored scores."""
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams.update({'font.family': 'serif', 'font.size': 8, 'axes.linewidth': 0.7,
                     'savefig.bbox': 'tight', 'legend.frameon': False})
M = json.load(open('results/metrics.json'))
DETS = ['STY', 'CHR', 'PPL', 'GBM']
DLAB = {'STY': 'STY', 'CHR': 'CHR', 'PPL': 'PPL', 'GBM': 'GBM'}
GROUPS = ['NOV-EN', 'LRN-EN', 'LRN-L2', 'EXP-EN', 'EXP-L2']
G6 = GROUPS + ['EXP-SCR']
GLAB = {'NOV-EN': 'CS1\nnovice', 'LRN-EN': 'Learner\n(English)', 'LRN-L2': 'Learner\n(non-Eng.)',
        'EXP-EN': 'Library\n(English)', 'EXP-L2': 'Library\n(non-Eng.)', 'EXP-SCR': 'Expert\nscripts'}
HATCH = ['', '////', '....', 'xxxx']
GREY = ['#2b2b2b', '#6e6e6e', '#a8a8a8', '#d9d9d9']

# ---------------------------------------------------------------- Fig 2: FPR by group
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
for ax, reg, title in zip(axes, ['G', 'D'], ['(a) Generic training (G)', '(b) In-domain training (D)']):
    w = 0.19
    x = np.arange(len(G6))
    for k, d in enumerate(DETS):
        F = M[reg]['fpr'][d]
        v = np.array([100 * F[g]['fpr'] for g in G6])
        lo = np.array([100 * F[g]['lo'] for g in G6]); hi = np.array([100 * F[g]['hi'] for g in G6])
        ax.bar(x + (k - 1.5) * w, v, w, color=GREY[k], edgecolor='black', linewidth=0.5, hatch=HATCH[k], label=DLAB[d],
               yerr=[v - lo, hi - v], error_kw=dict(lw=0.6, capsize=1.5))
    ax.axhline(5, ls='--', lw=0.7, color='black')
    ax.axvline(len(GROUPS) - 0.5, lw=0.5, color='#888888', ls=':')
    ax.set_xticks(x); ax.set_xticklabels([GLAB[g] for g in G6], fontsize=6.6)
    ax.set_title(title, fontsize=8, loc='left')
    ax.set_ylim(0, 100)
    ax.spines[['top', 'right']].set_visible(False)
axes[0].set_ylabel('False-flag rate on human code (%)')
axes[1].legend(ncol=2, fontsize=7, loc='upper left')
fig.tight_layout()
fig.savefig('figures/fig2_fpr_groups.png', dpi=300)
plt.close(fig)

# ---------------------------------------------------------------- Fig 3: counterfactual flag changes
ROWS = [('cmt_pt', 'Comments: Portuguese vs English'), ('cmt_zh', 'Comments: Chinese vs English'),
        ('cmt_ar', 'Comments: Arabic vs English'), ('l2eng', 'Learner-English comments'),
        ('ids_pt', 'Identifiers in Portuguese'), ('strip', 'All comments removed'),
        ('deidiom', 'Novice idioms (de-idiomised)'), ('idiom', 'Expert idioms (idiomised)'),
        ('noise', 'Irregular spacing (novice layout)'), ('black', 'black formatting (tidy layout)')]
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4), sharey=True)
MK = ['o', 's', '^', 'D']
for ax, reg, title in zip(axes, ['G', 'D'], ['(a) Generic training (G)', '(b) In-domain training (D)']):
    for k, d in enumerate(DETS):
        C = M[reg]['cf'][d]
        ys, xs, lo, hi = [], [], [], []
        for r, (tf, _) in enumerate(ROWS):
            e = C.get(f'{tf}|human')
            if not e:
                continue
            ys.append(r + (k - 1.5) * 0.17); xs.append(100 * e['dflag']); lo.append(100 * e['flo']); hi.append(100 * e['fhi'])
        xs, lo, hi = map(np.array, (xs, lo, hi))
        ax.errorbar(xs, ys, xerr=[xs - lo, hi - xs], fmt=MK[k], ms=3.2, mfc='white' if k % 2 else 'black',
                    mec='black', ecolor='black', elinewidth=0.6, capsize=1.2, label=d, lw=0)
    ax.axvline(0, lw=0.6, color='black')
    ax.set_yticks(range(len(ROWS))); ax.set_yticklabels([r[1] for r in ROWS], fontsize=7)
    ax.invert_yaxis()
    ax.set_xlabel('Change in false-flag rate on human code (pp)')
    ax.set_title(title, fontsize=8, loc='left')
    ax.spines[['top', 'right']].set_visible(False)
    for r in range(len(ROWS)):
        if r % 2 == 0:
            ax.axhspan(r - 0.5, r + 0.5, color='#f2f2f2', zorder=-1, lw=0)
axes[1].legend(fontsize=7, loc='lower right')
fig.tight_layout()
fig.savefig('figures/fig3_counterfactual.png', dpi=300)
plt.close(fig)

# ---------------------------------------------------------------- Fig 4: score distributions (GBM, D)
U = [json.loads(l) for l in open('data/all.jsonl', encoding='utf-8')]
z = np.load('results/scores_D.npz')
reps = sorted({int(k.split('|')[1]) for k in z.files if k.startswith('GBM|')})
nU = len(U)
s = np.mean([z[f'GBM|{r}|s'][:nU] for r in reps], axis=0)
t = np.mean([z[f'GBM|{r}|t5u'][:nU] for r in reps], axis=0)
pool = np.array([u['pool'] for u in U]); y = np.array([u['label'] for u in U])
fig, ax = plt.subplots(figsize=(3.5, 2.5))
LS = {'NOV-EN': '-', 'LRN-EN': '--', 'LRN-L2': '-.', 'EXP-EN': ':'}
for g, ls in LS.items():
    v = np.sort(s[(pool == g) & (y == 0)])
    ax.plot(v, 1 - np.arange(1, len(v) + 1) / len(v), ls=ls, color='black', lw=1, label=GLAB[g].replace('\n', ' '))
v = np.sort(s[np.isin(pool, GROUPS) & (y == 1)])
ax.plot(v, 1 - np.arange(1, len(v) + 1) / len(v), color='#888888', lw=1.6, label='AI (all groups)')
tm = float(np.median(t[np.isin(pool, GROUPS)]))
ax.axvline(tm, color='black', lw=0.6)
ax.text(tm + 0.15, 0.93, 'median\nthreshold', fontsize=6.3, va='top')
ax.set_xlabel('GBM log-odds score'); ax.set_ylabel('Share of units above score')
ax.set_ylim(0, 1.02)
ax.legend(fontsize=6.3, loc='lower left')
ax.spines[['top', 'right']].set_visible(False)
fig.savefig('figures/fig4_score_survival.png', dpi=300)
plt.close(fig)

# ---------------------------------------------------------------- Fig 5: mitigation trade-off
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.7))
METHODS = [('D', 'In-domain', 'o'), ('Dc', 'Canonicalised', 's'), ('Da', 'Augmented', '^'),
           ('local', 'Per-population threshold', 'D')]
for k, d in enumerate(['CHR', 'GBM']):
    ax = axes[k]
    for reg, lab, mk in METHODS:
        if reg == 'local':
            L = M['D']['local'][d]
            f = [100 * L[g]['fpr'] for g in GROUPS]; tp = [100 * L[g]['tpr'] for g in GROUPS]
        else:
            f = [100 * M[reg]['fpr'][d][g]['fpr'] for g in GROUPS]
            tp = [100 * M[reg]['tpr'][d][g]['t5'] for g in GROUPS]
        ax.plot([np.mean(tp)], [max(f) - min(f)], mk, ms=7, mfc='white', mec='black', mew=1.0, label=lab)
    ax.set_xlabel('Mean detection rate of AI code (%)')
    ax.set_ylabel('Spread of group false-flag rates (pp)')
    ax.set_title(f'({"ab"[k]}) {d}', fontsize=8, loc='left')
    ax.set_ylim(0, None)
    ax.spines[['top', 'right']].set_visible(False)
axes[1].legend(fontsize=6.5, loc='lower left')
fig.tight_layout()
fig.savefig('figures/fig5_mitigation.png', dpi=300)
plt.close(fig)
print('figures written')
