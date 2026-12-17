"""Figure 1: the audit framework (data pools -> matched AI re-implementation ->
detectors under two training regimes -> observational, counterfactual and
mitigation analyses)."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams.update({'font.family': 'serif', 'font.size': 8, 'savefig.bbox': 'tight'})
fig, ax = plt.subplots(figsize=(7.2, 4.1))
ax.set_xlim(0, 100); ax.set_ylim(0, 58); ax.axis('off')

def box(x, y, w, h, title, body, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.4,rounding_size=1.2', fc=fc, ec='#333333', lw=0.8))
    ax.text(x + w / 2, y + h - 2.2, title, ha='center', va='top', fontweight='bold', fontsize=8)
    ax.text(x + w / 2, y + h - 6.3, body, ha='center', va='top', fontsize=6.8 if w < 30 else 6.6, linespacing=1.35)

def arrow(x1, y1, x2, y2, label=None, dy=1.2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>', mutation_scale=9, lw=0.8, color='#333333'))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + dy, label, ha='center', va='bottom', fontsize=6.3, style='italic')

# column 1: human pools
box(1, 31, 24, 25, 'Human code (pre-AI)',
    'NOV  CS1 submissions\nLRN-EN / LRN-L2  learner\nexercise scripts\nEXP-EN / EXP-L2  library\nfunctions, PyPI 2014-2020\nEXP-SCR  expert scripts\n(control, scored only)\nTRAIN  disjoint libraries', '#e8eef7')
box(1, 2, 24, 25, 'Matched AI code',
    'task description written\nfrom each sampled unit\n(describer never codes)\n\ngenerator sees only the\ndescription, in its language\n4 Claude models,\nplain / student persona', '#f6ece2')
arrow(13, 31, 13, 27.2)
ax.text(14.2, 29.1, 'describe', ha='left', va='center', fontsize=6.3, style='italic')
# column 2: detectors
box(33, 31, 22, 25, 'Detectors',
    'STY  stylometry + LR\nCHR  char n-grams + LR\nPPL  zero-shot likelihood\n(4-gram LM, CPython)\nGBM  boosted trees on\nstyle + n-gram SVD', '#e9f3e6')
box(33, 2, 22, 25, 'Training regimes',
    'G  generic: TRAIN only,\nthreshold at 5% / 1% FPR\non held-out libraries\n\nD  in-domain: grouped\n5-fold cross-fitting,\nthreshold from inner folds', '#e9f3e6')
arrow(25.6, 43, 32.4, 43)
arrow(25.6, 14, 32.4, 14)
arrow(44, 27.2, 44, 30.6)
# column 3: analyses
box(63, 40, 35, 16, 'Observational audit',
    'false-flag rate of honest code by group\nFPR ratios, two-level bootstrap CIs\nGEE separating script form from author\nflag PPV and per-learner term risk', '#f3e8f3')
box(63, 21, 35, 16, 'Counterfactual audit',
    'rewrites that change one trait, with\nbehaviour checked on test suites:\ncomment and identifier language,\nlearner English, idioms and layout', '#f3e8f3')
box(63, 2, 35, 16, 'Mitigations',
    'canonicalisation (strip comments)\ncounterfactual data augmentation\nper-population threshold calibration', '#f3e8f3')
for yy in (48, 29, 10):
    arrow(55.8, 43 if yy == 48 else (29 if yy == 29 else 14), 62.4, yy)
fig.savefig('figures/fig1_framework.png', dpi=300)
print('ok')
