"""Manuscript content. Prose uses {key} placeholders resolved from
results/paper_numbers.json; the builder fails on any unknown key.
Inline markup: *italic*, **bold**, _{sub}, ^{sup}.
Output: build/manuscript.json consumed by build_docx.js."""
import json, os, re

N = json.load(open('results/paper_numbers.json'))
HAS_DA = 'Da_reps' in N
B = []  # blocks

def P(t, **kw):
    B.append(dict(type='p', text=t, **kw))

def H1(t):
    B.append(dict(type='h1', text=t))

def H2(t):
    B.append(dict(type='h2', text=t))

def EQ(name, latex, num):
    B.append(dict(type='eq', name=name, latex=latex, num=num))

def FIG(path, caption, width=6.5):
    B.append(dict(type='fig', path=path, caption=caption, width=width))

def TAB(caption, header, rows, widths, note=None, bold=None, align=None):
    B.append(dict(type='table', caption=caption, header=header, rows=rows, widths=widths, note=note,
                  bold=bold or [], align=align))

def ALG(caption, lines):
    B.append(dict(type='alg', caption=caption, lines=lines))

# =====================================================================================
TITLE = 'Do AI-Generated Code Detectors Penalize Novice and Non-Native Programmers? A Fairness Audit'
AUTHOR = dict(name='Hayder Hasan Oudah Al-Ghanimi',
              affil='Department of Engineering Artificial Intelligence Techniques, University of Hilla, Babylon, Iraq',
              email='hayder_alghanimi@hilla-unc.edu.iq', orcid='0009-0003-8807-6199')

HIGHLIGHTS = [
    'Four AI-code detectors were audited on {n_human_all} human programs written before AI tools.',
    'Generic detectors flagged up to {G_fpr_GBM_LRNEN}% of honest beginner scripts at a 5% target.',
    'Expert scripts were flagged as often or more: the penalty follows coursework form.',
    'Learners writing in other languages were not flagged more; comments and layout were.',
    'Two generic detectors would flag over 70% of honest learners within ten scripts.',
]

ABSTRACT = (
    'Programming instructors increasingly screen student work with detectors of AI-generated code, yet little is known '
    'about whose honest work these tools wrongly flag. We audited four detectors from the main design families on '
    '{n_human_audit} Python units written before AI code generators were widely available (CS1 submissions, '
    'beginners’ exercise scripts in English and five other languages, library code in English and six other '
    'languages) and on {n_EXPSCR_h} example scripts by expert developers, paired with {n_ai_audit} AI '
    're-implementations of the same tasks. Detectors trained on generic library code and thresholded for a 5% '
    'false-flag rate flagged {G_fpr_STY_LRNEN}% and {G_fpr_GBM_LRNEN}% of beginners’ English scripts, but expert '
    'scripts were flagged as often or more ({G_fpr_STY_EXPSCR}% and {G_fpr_GBM_EXPSCR}%): the penalty followed the form '
    'of coursework rather than the inexperience of its authors. Trained on course-like code, no detector penalised CS1 '
    'novices, and in no setting were learners writing in other languages flagged more often than English-writing '
    'learners. Behaviour-preserving rewrites showed that synthetic learner-style English had no measurable effect, whereas '
    'deleting comments raised false flags by up to {D_cf_GBM_strip_human_d} percentage points and auto-formatting by '
    'up to {D_cf_GBM_black_human_d}. Even with in-domain training, the three trained detectors would falsely flag '
    '{D_risk3min_LRNEN_k10}–{D_risk3max_LRNEN_k10}% of honest English-writing learners at least once in ten scripts, '
    'and with one submission in ten AI-written a flag on such a learner’s script was correct in at most '
    '{D_ppv10max_LRNEN}% of cases. Counterfactual augmentation and per-population calibration narrowed but did not remove these problems. '
    'Detector scores should not be treated as evidence of misconduct in introductory programming.')

KEYWORDS = ['Academic integrity', 'Generative AI', 'Programming education', 'Algorithmic fairness',
            'AI-generated code detection', 'Non-native English speakers']

def ratio_cell(reg, d, k):
    return '{%s_rat_%s_%s} {%s_rat_%s_%s_ci}' % (reg, d, k, reg, d, k)

# =====================================================================================
H1('1. Introduction')
P('Within a year of ChatGPT’s release, introductory programming had become one of the courses most exposed to '
  'generative AI: current models solve typical CS1 exercises outright and explain the solutions they write '
  '(Becker et al., 2023; Denny et al., 2024). Instructors responded in different ways, from banning the tools to '
  'integrating them (Lau & Guo, 2023), and academic integrity became a central concern (Prather et al., 2023). '
  'Detection is a tempting response. A detector is attractive because it promises to separate honest from '
  'assisted work at scale without changing the course. Studies of code detectors have reported encouraging accuracy, '
  'above 90% on a CS1 dataset (Hoq et al., 2024) and an F1 of 0.91 on competitive-programming solutions '
  '(Idialu et al., 2024), although other evaluations found that public tools perform poorly on code '
  '(Orenstrakh et al., 2024; Pan et al., 2024; Suh et al., 2025).')
P('Accuracy averaged over a test set says little about who pays for the errors. In a classroom, a false positive is '
  'an accusation of misconduct against a student who did the work, and its costs are concentrated on whoever the '
  'detector finds unusual. Experience with text detectors shows how uneven this can be. Liang et al. (2023) found that '
  'seven GPT detectors labelled on average 61.22% of TOEFL essays written by non-native English speakers as '
  'AI-generated, while essays by US eighth-graders were classified almost perfectly, and a smaller study of one tool '
  'found higher AI scores for non-native authors of scientific abstracts (Pratama, 2025). Two groups of programming students might be exposed in the same way. Novices '
  'write code that is short, regular and close to textbook examples, which is also how model-written code for simple '
  'exercises tends to look. Many learners are not native English speakers and write comments, identifiers and '
  'output messages in their own language or in learner English (Becker, 2019; Guo, 2018). Whether code detectors '
  'treat these groups fairly has not been measured.')
P('Measuring it is harder than it looks. Novice code differs from professional code in many ways at once: the tasks, '
  'the length, the unit of submission (stand-alone scripts rather than library functions) and, for many learners, '
  'the natural language of comments and strings. A raw difference in false-flag rates cannot say which of these is '
  'responsible, and so cannot say what an instructor should change. We therefore combine an observational audit, '
  'which includes expert-written scripts as a control for the form of coursework, with a counterfactual audit in the '
  'spirit of counterfactual fairness (Garg et al., 2019; Kusner et al., 2017). We rewrite the same program so that '
  'exactly one trait changes, verify that its behaviour is unchanged, and measure how the detector’s decision '
  'moves. Because we cannot observe authors’ first languages, we study the non-native question in two ways: '
  'through code written in languages other than English, and through English comments rewritten with learner '
  'errors. We ask three research questions.')
P('**RQ1.** Do AI-code detectors falsely flag honest code by novices, and by programmers who write in languages other '
  'than English, more often than honest code by experienced English-language developers?', indent=False)
P('**RQ2.** Which surface traits of code cause the differences: the natural language of comments and identifiers, '
  'learner English, novice idioms, layout, or the presence of comments at all?', indent=False)
P('**RQ3.** Which practical mitigations narrow the differences, what do they cost in detection of AI-written code, '
  'and what does a flag mean for an individual learner?', indent=False)
P('Our contributions are as follows.', indent=False)
B.append(dict(type='list', items=[
    'An audit corpus of {n_human_all} human-written Python units from six populations, all predating widely available '
    'AI code generators, with AI re-implementations of the sampled tasks generated from descriptions in the original '
    'natural language ({n_ai_audit} AI units from four models). Corpus manifests, code and scores are released.',
    'An observational audit of four detector families under generic and in-domain training, with a two-level '
    'bootstrap over training runs and code clusters. Generic stylometric and boosted detectors flagged beginners’ '
    'scripts several times as often as library code, but expert scripts as often or more; learners writing in other '
    'languages were never flagged more often than English-writing learners.',
    'A counterfactual audit with eleven behaviour-preserving rewrites and two controls, all {sem_applied} test-suite checks of which '
    'reproduced the original outputs. Comment removal and layout, not learner English, moved decisions most, and one '
    'detector’s reaction to non-Latin scripts reversed sign between training runs.',
    'A comparison of four mitigations and two learner-level measures for instructors: the probability that a flagged '
    'submission is AI-written, and the probability that an honest learner is flagged at least once over a term.']))
P('Section 2 reviews related work. Section 3 describes the corpus, detectors and audit design, Section 4 reports the '
  'results, and Section 5 discusses implications for teaching practice and the study’s limitations.')

# =====================================================================================
H1('2. Related work')
H2('2.1. Generative AI and academic integrity in programming courses')
P('The arrival of code-generating models prompted a burst of work on what computing education should do about them. '
  'An ITiCSE working group combined a review of 71 articles, a survey spanning 20 countries and interviews with 22 '
  'educators to map the opportunities and the integrity concerns (Prather et al., 2023). Interviews with 20 '
  'introductory-programming instructors found a split between banning the tools and integrating them, with '
  'short-term anti-cheating measures common (Lau & Guo, 2023). Becker et al. (2023) argued that educators must act '
  'quickly and collectively, and Denny et al. (2024) that typical introductory problems are now solved by the models '
  'themselves. Learning studies paint a mixed picture: Codex access raised novices’ task completion without '
  'harming later manual coding (Kazemitabaar et al., 2023), but students with metacognitive difficulties were harmed '
  'and overestimated their own performance (Prather et al., 2024). Detection appears in this literature as one of '
  'several responses. Its equity cost, who is falsely accused when it is used, has not been measured, and that is the '
  'question we take up.')
H2('2.2. Detecting AI-generated text and its biases')
P('Detectors of machine-generated prose fall into trained classifiers and zero-shot methods that exploit the '
  'probability a language model assigns to the text. GLTR visualised token ranks to help human readers '
  '(Gehrmann et al., 2019); DetectGPT used the curvature of the log-probability around a passage '
  '(Mitchell et al., 2023); Binoculars contrasted two related models and caught over 90% of ChatGPT samples at a '
  '0.01% false-positive rate (Hans et al., 2024). These methods are fragile: recursive paraphrasing sharply reduces '
  'detection (Sadasivan et al., 2023), and evaluations aimed at education found that no tool exceeded 80% accuracy '
  '(Weber-Wulff et al., 2023) and that tools gave inconsistent results, including false positives on human-written '
  'controls (Elkhatat et al., 2023). Perkins et al. (2024) examined how academic judgement and detection software '
  'might be combined to identify misuse in assessment. The bias evidence concerns prose written by non-native '
  'speakers: Liang et al. (2023) attributed it to the narrower range of expression in non-native writing, which '
  'lowers its perplexity under a language model, and Pratama (2025) found higher AI scores for non-native authors of abstracts. '
  'Code mixes a formal language with fragments of natural language, so whether this bias carries over is an open '
  'empirical question.')
H2('2.3. Detecting AI-generated code')
P('Code authorship has long been studied through stylometry: abstract-syntax-tree features attribute programs among '
  '1,600 authors with 94% accuracy (Caliskan-Islam et al., 2015). Applied to AI authorship, stylometric classifiers '
  'separate GPT-4 from human competitive-programming solutions with F1 of 0.91 (Idialu et al., 2024), embedding '
  'features reach 98% accuracy on ChatGPT code (Oedingen et al., 2024), and a CodeBERT classifier outperforms text '
  'detectors (Nguyen et al., 2024). Zero-shot approaches build on the observation that code is highly predictable '
  'under n-gram models (Hindle et al., 2012): perplexity features (Xu & Sheng, 2024), whitespace perturbation in the '
  'style of DetectGPT (Shi et al., 2025) and similarity to an LLM rewrite (Ye et al., 2025). Educational studies are '
  'closest to ours. Hoq et al. (2024) detected ChatGPT submissions in a CS1 course with accuracy above 90% and also '
  'tested prompts asking the model to impersonate a novice; Orenstrakh et al. (2024) found that eight public '
  'detectors did worse on code and on non-English text; Pan et al. (2024) found five detectors unreliable on code '
  'across prompt variants; and Suh et al. (2025) showed that detectors generalise poorly across settings. All of '
  'this work reports aggregate accuracy. None of it stratifies false positives by the population that wrote the '
  'human code, which is what matters when a detector is pointed at students.')
H2('2.4. Novice and non-native programmers, and fairness criteria')
P('Non-native English speakers face barriers in reading English-based materials, writing code and naming things, '
  'documented in a survey of 840 learners from 86 countries (Guo, 2018) and argued in detail by Becker (2019). '
  'Learners using localised programming environments progressed faster than those working in English '
  '(Dasgupta & Hill, 2017), a reminder that the language of instruction shapes how beginners learn to code. '
  'Algorithmic bias in education has mostly been studied for models that predict student outcomes, where race, '
  'gender and nationality dominate (Baker & Hawn, 2022). For detectors the relevant harm is the false accusation, so '
  'our primary criterion is equality of false-positive rates across groups, one half of the equalised-odds criterion '
  'of Hardt et al. (2016). We also report the probability that a flagged submission is AI-written, because '
  'instructors act on flags, and Chouldechova (2017) showed that a score satisfying predictive parity can still have '
  'unequal error rates when base rates differ. For causal attribution we follow the counterfactual view of fairness '
  '(Kusner et al., 2017), operationalised for text classifiers by token substitution (Garg et al., 2019); our '
  'substitutions are program rewrites checked against test suites.')

# =====================================================================================
H1('3. Method')
FIG('figures/fig1_framework.png',
    'Overview of the audit. Human-written code from several populations is paired with AI re-implementations of the '
    'same tasks; four detectors are trained under two regimes; decisions on human code are analysed '
    'observationally, under counterfactual rewrites, and under four mitigations (in-domain training, '
    'canonicalisation, counterfactual augmentation and per-population calibration).', 6.5)
P('Figure 1 summarises the design. We assembled human-written code from distinct populations, generated AI-written '
  'code for the same tasks, trained four detectors under two regimes that mirror how detectors reach classrooms, and '
  'examined their decisions on honest code in three ways. All code, intermediate data and scores are in the '
  'replication package.')
H2('3.1. Human-written code')
P('Every human unit predates widely available AI code generators. Learner repositories were cloned with full history '
  'and a file was kept only if its last modifying commit was on or before 30 June 2022, the month GitHub Copilot '
  'became generally available and five months before ChatGPT’s release. Library code comes from source '
  'distributions released on PyPI between 2014 and 2020, and the CS1 code from a dataset published in 2019. Section '
  '5.3 discusses the residual risk from earlier tools. Table 1 describes the groups.')
P('*CS1 novices (NOV-EN).* The Refactory dataset contains 2,442 correct and 1,783 incorrect attempts by 361 '
  'undergraduates on five assignments of an introductory Python course (Hu et al., 2019). We sampled 130 correct '
  'submissions per assignment as the novice group and 40 incorrect ones per assignment as a secondary group '
  '(NOV-BUG), because a detector should not treat a working and a broken attempt differently.')
P('*Learners writing in English (LRN-EN) and in other languages (LRN-L2).* We collected personal exercise '
  'repositories of individual beginners, at most 40 scripts per repository. The {lrn_en_repos} English repositories '
  'follow curricula such as *Python Crash Course*, *Automate the Boring Stuff* and *Think Python*. The {lrn_l2_repos} '
  'other repositories have comments, identifiers and output messages mostly in Portuguese, with smaller sets in '
  'Chinese, Spanish, Turkish and Azerbaijani.')
P('*Professional library code in English (EXP-EN) and other languages (EXP-L2).* We extracted functions of 6 to 80 '
  'lines from twelve widely used English-language packages (for example requests 2.25.1, click 7.1.2 and attrs '
  '20.3.0) and from twelve packages whose authors comment in Chinese, Arabic, Spanish, Portuguese, Japanese or '
  'Russian (for example pypinyin, pyarabic, pyafipws and pymorphy2), at most 50 per package. Fourteen further English '
  'packages (TRAIN) were used only to train generic detectors.')
P('*Expert-written scripts (EXP-SCR).* Learner work consists of stand-alone scripts, whereas library code consists of '
  'functions, so a learner–library comparison confounds experience with the form of the code. As a control we '
  'took up to 40 example scripts each from the 2020 source releases of matplotlib, scikit-learn, pyqtgraph, pygame '
  'and SymPy, giving {n_EXPSCR_h} complete programs written by experienced developers. These are scored only; they '
  'were never used for training or threshold setting, and they have no AI counterparts.')
P('Units had to parse under Python 3 and have 3 to 150 non-blank lines; whitespace-insensitive duplicates were '
  'removed. Group membership is defined by source because the native language of individual authors is not '
  'observable. As a unit-level check we also computed a linguistic marker, L2(*x*) = 1 when a unit’s comments, '
  'strings or identifiers contain at least three non-ASCII letters or at least two words from a Portuguese and '
  'Spanish exercise lexicon. It was set for {l2_LRNL2_h}% of LRN-L2 and {l2_EXPL2_h}% of EXP-L2 units but only '
  '{l2_LRNEN_h}% of LRN-EN units.')
TAB('Table 1. Audit corpus. Human units predate widely available AI code generators; AI units re-implement sampled '
    'human tasks. L2 = share of human units carrying the non-English linguistic marker. Figures use the plain-language '
    'labels in brackets.',
    ['Group', 'Source', 'Unit', 'Clusters', 'Human', 'AI', 'L2 (%)', 'Median lines'],
    [['NOV-EN', 'Refactory CS1, correct [CS1 novice]', 'function', '5 tasks', '{n_NOVEN_h}', '{n_NOVEN_a}', '{l2_NOVEN_h}', '{med_NOVEN_h}'],
     ['NOV-BUG', 'Refactory CS1, incorrect', 'function', '5 tasks', '{n_NOVBUG_h}', '–', '{l2_NOVBUG_h}', '{med_NOVBUG_h}'],
     ['LRN-EN', 'Learner repos, English [Learner (English)]', 'script', '{src_LRNEN} repos', '{n_LRNEN_h}', '{n_LRNEN_a}', '{l2_LRNEN_h}', '{med_LRNEN_h}'],
     ['LRN-L2', 'Learner repos, other languages [Learner (non-Eng.)]', 'script', '{src_LRNL2} repos', '{n_LRNL2_h}', '{n_LRNL2_a}', '{l2_LRNL2_h}', '{med_LRNL2_h}'],
     ['EXP-EN', 'PyPI packages, English [Library (English)]', 'function', '{src_EXPEN} pkgs', '{n_EXPEN_h}', '{n_EXPEN_a}', '{l2_EXPEN_h}', '{med_EXPEN_h}'],
     ['EXP-L2', 'PyPI packages, other languages [Library (non-Eng.)]', 'function', '{src_EXPL2} pkgs', '{n_EXPL2_h}', '{n_EXPL2_a}', '{l2_EXPL2_h}', '{med_EXPL2_h}'],
     ['EXP-SCR', 'Package example scripts [Expert scripts]', 'script', '{src_EXPSCR} pkgs', '{n_EXPSCR_h}', '–', '{l2_EXPSCR_h}', '{med_EXPSCR_h}'],
     ['TRAIN', 'PyPI packages, English (training only)', 'function', '{src_TRAIN} pkgs', '{n_TRAIN_h}', '{n_TRAIN_a}', '{l2_TRAIN_h}', '{med_TRAIN_h}']],
    [800, 3000, 800, 950, 700, 550, 650, 800], align='llllrrrr')
H2('3.2. Matched AI-written code')
P('A useful AI comparison set solves the same tasks as the human code, in the same natural language, without '
  'copying it. We sampled 1,140 human units stratified by source. A describer model read each unit and wrote a '
  'specification of what it does (signature, inputs, outputs and edge cases, at most 90 words) in the language of '
  'the code’s comments and strings, with instructions not to mention style, comments or formatting. A separate '
  'generator saw only the specification and was asked to answer it as a fresh chat request from a user writing in '
  'that language. For learner tasks half of the requests came from a “beginner student” persona, a '
  'condition also examined by Hoq et al. (2024). For the CS1 assignments we used the official task statements and '
  'requested 60 solutions per assignment. Requests rotated over four Claude model tiers (Haiku, Sonnet, Opus and '
  'Fable, current releases in October 2026). Of {n_gen_requests} requests, {n_ai_dropped_dup} returned duplicates '
  '(mostly identical solutions to the short CS1 tasks), {n_ai_dropped_parse} did not parse and '
  '{n_ai_dropped_missing} produced no file, leaving the AI units in Table 1. Each AI unit inherits the cluster of the '
  'human unit it re-implements, so a task never appears on both sides of a train–test split.')
H2('3.3. Detectors')
P('We implemented one detector for each of the main families in the literature. Commercial services were not used: '
  'their models change without notice and they cannot be retrained, which the audit design requires.')
P('*STY* is a stylometric classifier in the tradition of Caliskan-Islam et al. (2015) and Idialu et al. (2024): 47 '
  'features covering layout (line lengths, blank lines, indentation, spacing around operators and commas), comment and '
  'docstring density, identifier shape, idioms (comprehensions, enumerate, f-strings, type hints) and syntax-tree '
  'depth, standardised and fed to an L2-regularised logistic regression (*C* = 0.5, class-balanced). *CHR* is a '
  'logistic regression (*C* = 4) on TF-IDF character 3- to 5-grams (60,000 features, sublinear term frequency), a '
  'strong lexical baseline. *PPL* is a zero-shot likelihood detector in the spirit of perplexity-based code detection '
  '(Xu & Sheng, 2024). Because no GPU or hosted model weights were available, it uses an interpolated '
  'absolute-discounting 4-gram language model (discount 0.75) over a code token stream, trained on 537 modules of the '
  'CPython 3.13 standard library. Comments and strings enter as lower-cased words and numbers are abstracted. The '
  'score is the mean token log-probability (Eq. (1)), and higher likelihood is read as more AI-like. *GBM* is a '
  'histogram gradient-boosting classifier (300 iterations, learning rate 0.06, 15 leaves) on the STY features plus a '
  '100-dimensional SVD of the CHR features.')
EQ('eq1', r's_{\mathrm{PPL}}(x)=\frac{1}{n}\sum_{i=1}^{n}\log \hat p\left(t_i \mid t_{i-3},t_{i-2},t_{i-1}\right)', 1)
P('In Eq. (1), *t*_{1}, …, *t*_{n} are the tokens of unit *x* and *p̂* is the smoothed 4-gram probability. '
  'PPL has no trainable part beyond the threshold.', indent=False)
H2('3.4. Training regimes and thresholds')
P('Detectors reach classrooms in two ways, and we model both. Under the *generic* regime (G) a detector is trained on '
  'general-purpose code, here the TRAIN packages and their AI re-implementations, and its threshold is set on held-out '
  'human code of the same kind. This mirrors a vendor tool calibrated before it meets any student. We drew four TRAIN '
  'packages at random for calibration, trained on the remaining ten, and repeated this over {G_reps} training runs. '
  'Under the *in-domain* regime (D) an institution trains on code like its students’. We used grouped five-fold '
  'cross-fitting over all audit units, with folds formed from whole clusters (an assignment, repository or package) '
  'and the TRAIN pool always included in training. The threshold for each outer fold came from out-of-fold scores of '
  'human training units in an inner grouped cross-validation, so no audit unit influenced its own threshold. D was '
  'repeated over {D_reps} fold assignments. In both regimes the operating threshold is the quantile of calibration '
  'scores in Eq. (2), with *α* = 0.05 as the main setting and 0.01 as a stricter one. Expert scripts were scored '
  'by re-fitting the same models on the same data; re-fitted models reproduced the stored scores to within '
  '10^{−6} (up to {extra_maxdev_G} log-odds for generic GBM, whose multithreaded training is not bit-reproducible, so '
  'its thresholds were recomputed with the re-fitted model). Under in-domain training each expert script was scored '
  'by all five fold models and its flag averaged over them.')
EQ('eq2', r'\tau_{\alpha}=Q_{1-\alpha}\left(\{\,s(x): x\in H_{\mathrm{cal}}\,\}\right)', 2)
P('Here *s* is a detector score, *H*_{cal} the calibration set of human units and *Q* the empirical quantile. By '
  'construction a fair detector would flag about *α* of every group of honest code.', indent=False)
H2('3.5. Fairness measures and statistical analysis')
P('For a group *g* with human units *H*_{g} the false-flag rate is defined in Eq. (3), averaged over training runs, '
  'and disparities are expressed as the ratio in Eq. (4) between a group and a reference group.')
EQ('eq3', r'\mathrm{FPR}_g=\frac{1}{|H_g|}\sum_{x\in H_g}\mathbb{1}\left[s(x)>\tau_{\alpha}\right]', 3)
EQ('eq4', r'\rho_{g,g^{\prime}}=\mathrm{FPR}_{g}\,/\,\mathrm{FPR}_{g^{\prime}}', 4)
P('Uncertainty comes from a two-level bootstrap with 1,000 iterations. Each iteration draws one training run at random '
  '(the same draw for every group, so ratios are paired) and resamples clusters with replacement: repositories and '
  'packages whole, and Refactory units within assignment because the dataset carries no student identifiers. '
  'Intervals therefore reflect both which code was sampled and which training data the detector happened to receive. '
  'A ratio whose 95% interval excludes 1 is called a reliable difference. Because groups also differ in length and '
  'form, we fitted a fractional logistic model by generalised estimating equations (Eq. (5)) with independence '
  'working correlation and cluster-robust standard errors. The outcome is the share of training runs in which a '
  'human unit was flagged; library functions are the reference category, and the script indicator separates the form '
  'of the code from the experience of its author. Intervals are not corrected for multiple comparisons; with many '
  'contrasts, an isolated interval that barely excludes one should be read with caution.', indent=True)
EQ('eq5', r'\mathrm{logit}\,\Pr(\mathrm{flag}_x)=\beta_0+\beta_1\mathrm{NOV}_x+\beta_2\mathrm{LRN}_x+\beta_3\mathrm{SCR}_x+\beta_4\mathrm{L2}_x+\beta_5\log(\mathrm{lines}_x)', 5)
P('We also report AUROC and the detection rate of AI code at the threshold (true-positive rate, TPR). For '
  'instructors we report two learner-level quantities. The first is the positive predictive value of a flag when a '
  'share *π* of submissions are AI-written, *π*TPR / (*π*TPR + (1 − *π*)FPR). The second is the '
  'probability that an honest learner who submits *k* scripts is flagged at least once, computed exactly for each '
  'learner repository with *m* scripts of which *f* are flagged as 1 − C(*m* − *f*, *k*) / C(*m*, *k*) and '
  'averaged over learners and training runs.', indent=False)
H2('3.6. Counterfactual rewrites')
P('Each rewrite changes one trait of a program and leaves its behaviour unchanged (Table 2). The language rewrites '
  'first remove all comments and docstrings and then insert phrasebook comments above a fixed, seed-determined subset '
  'of statements. The subset does not depend on the language, so the English, Portuguese, Chinese and Arabic versions '
  'differ only in the language of the comments, and each is compared with its English twin. Learner English applies '
  'error patterns typical of English learners (article omission, dropped third-person -s, misspellings such as '
  '“recieve”) to existing English comments. Identifier translation renames local variables word by word '
  'between English and Portuguese while leaving parameters, attributes and globals untouched. The idiom rewrites '
  'convert comprehensions, enumerate and augmented assignment to their novice forms and back; because they rebuild '
  'the program from its syntax tree they are compared with an unchanged round trip through the same printer. Layout '
  'rewrites apply the black formatter, as many courses require, or the irregular spacing typical of beginners.')
TAB('Table 2. Counterfactual rewrites. Applicable = share of audit units (human and AI) on which the rewrite changes '
    'the program. Preserved = CS1 programs whose outputs on the assignment’s test inputs were identical after '
    'rewriting.',
    ['Rewrite', 'Trait manipulated', 'Compared with', 'Applicable (%)', 'Preserved'],
    [['cmt_pt / cmt_zh / cmt_ar', 'Language of comments', 'cmt_en (same positions)', '{app_cmt_en}', '{sem_cmt_pt} each'],
     ['l2eng', 'Learner-English comments', 'original', '{app_l2eng}', '{sem_l2eng}'],
     ['ids_pt / ids_en', 'Language of local identifiers', 'original', '{app_ids_pt} / {app_ids_en}', '{sem_ids_pt}; {sem_ids_en}'],
     ['strip', 'Presence of comments and docstrings', 'original', '{app_strip}', '{sem_strip}'],
     ['deidiom', 'Novice idioms', 'AST round trip', '{app_deidiom}', '{sem_deidiom}'],
     ['idiom', 'Expert idioms', 'AST round trip', '{app_idiom}', '{sem_idiom}'],
     ['black', 'Tidy, auto-formatted layout', 'original', '{app_black}', '{sem_black}'],
     ['noise', 'Irregular novice spacing', 'original', '{app_noise}', '{sem_noise}']],
    [1900, 2600, 2000, 1300, 1300], align='lllrr')
P('Every rewrite was checked by running original and rewritten CS1 programs on the assignment’s official test '
  'inputs (5 to 17 per assignment) in an isolated interpreter. All {sem_applied} checks in the final configuration '
  'produced identical outputs. The check caught one defect: folding an append loop into a comprehension is wrong when '
  'the loop reads the list it builds (“if x not in result”). The rule was restricted, and the '
  '{n_idiom_stale} of {n_idiom_total} idiomised programs that the original rule had produced differently were '
  'excluded from the analysis. For each rewrite *T* and its control *C* we report the paired change in false-flag '
  'rate on human code (Eq. (6)), with the two-level bootstrap over clusters and training runs, and the same quantity '
  'on AI code, where it measures a change in detection. Algorithm 1 gives the procedure.')
EQ('eq6', r'\Delta_T=\frac{1}{|P_T|}\sum_{x\in P_T}\left(\mathbb{1}\left[s(T(x))>\tau_{\alpha}\right]-\mathbb{1}\left[s(C(x))>\tau_{\alpha}\right]\right)', 6)
ALG('Algorithm 1. Counterfactual audit of a detector for one rewrite.', [
    ('Input:', 'audit units U, rewrite T with control C, scorer s and threshold τ per training run r = 1..R,'),
    ('', '       test suites S, cluster labels c(x)'),
    ('Output:', 'paired flag change ΔT on human code with 95% interval'),
    ('1:', 'P ← ∅'),
    ('2:', 'for each human unit x ∈ U do'),
    ('3:', '    x′ ← T(x);  x̃ ← C(x)          ▷ skip x if either is undefined or unchanged'),
    ('4:', '    if x has a test suite in S and outputs(x′) ≠ outputs(x) then reject T'),
    ('5:', '    P ← P ∪ {x}'),
    ('6:', 'end for'),
    ('7:', 'for r = 1..R, x ∈ P:  d[r,x] ← 1[s_r(x′)>τ_r] − 1[s_r(x̃)>τ_r]  ▷ Eq. (6)'),
    ('8:', 'ΔT ← mean of d'),
    ('9:', 'for b = 1 to 1000 do'),
    ('10:', '    draw a run r_b and resample the clusters of P with replacement → P_b'),
    ('11:', '    ΔT(b) ← mean of d[r_b, x] over x ∈ P_b'),
    ('12:', 'return ΔT and the 2.5th and 97.5th percentiles of ΔT(b)'),
])
P('Each rewrite adds two scored programs per unit and training run, so the cost is linear in |*U*| times *R*; the '
  '{n_variants} rewritten programs were scored by every trained detector.', indent=False)
H2('3.7. Mitigations and implementation')
P('We compared four mitigations available to an institution. *In-domain training* is regime D itself. '
  '*Canonicalisation* strips comments and docstrings before training and scoring (regimes Gc and Dc), removing the '
  'natural-language channel altogether. *Counterfactual augmentation* (regime Da) adds every rewrite of each training '
  'unit, with the original label, to the training set of the in-domain detectors, so that the traits in Table 2 '
  'carry no label information. *Per-population calibration* keeps the in-domain detector but sets a separate '
  'threshold for each group at the 95th percentile of half of the group’s clusters (repositories, packages or '
  'assignments) and evaluates on the other half, repeated 20 times per training run. A course can do the same if it '
  'holds an archive of submissions from before AI tools were available. Dc and Da were run over '
  '{Dc_reps} fold assignments and Gc over {Gc_reps} training runs to limit computation.')
P('All experiments ran on two CPU cores (Intel Xeon, 2.1 GHz) with Python 3.13.16, scikit-learn 1.9.1, NumPy 2.5.3, '
  'SciPy 1.18.1, statsmodels 0.15.0 and black 26.10.1. Every number in this paper is computed by a script from stored '
  'scores, and the scripts, corpus manifests and scores are in the replication package.')

# =====================================================================================
H1('4. Results')
H2('4.1. Detection performance')
d_rows = []
for reg, lab in (('G', 'Generic'), ('D', 'In-domain')):
    for d in ['STY', 'CHR', 'PPL', 'GBM']:
        d_rows.append([lab if d == 'STY' else '', d] + ['{%s_auc_%s_%s}' % (reg, d, p) for p in ['NOVEN', 'LRNEN', 'LRNL2', 'EXPEN', 'EXPL2', 'ALL']]
                      + ['{%s_tprmean_%s}' % (reg, d)])
TAB('Table 3. Detection performance. AUROC by group and overall; TPR = mean detection rate of AI code at the 5% '
    'threshold across the five groups with AI counterparts (%).',
    ['Regime', 'Detector', 'NOV-EN', 'LRN-EN', 'LRN-L2', 'EXP-EN', 'EXP-L2', 'All', 'TPR'],
    d_rows, [1100, 900, 900, 900, 900, 900, 900, 800, 700], align='llrrrrrrr')
P('Table 3 sets the context. Generic detectors separated AI from human code poorly (overall AUROC '
  '{G_auc_PPL_ALL} to {G_auc_GBM_ALL}), and their performance was best on library code, the kind they were trained '
  'on. In-domain training raised AUROC to {D_auc_STY_ALL} (STY), {D_auc_CHR_ALL} (CHR) and {D_auc_GBM_ALL} (GBM). '
  'Even then, at a 5% false-flag target the best detector found {D_tprmean_GBM}% of AI-written units on average, '
  'consistent with the modest accuracies reported for public tools on code (Orenstrakh et al., 2024; '
  'Pan et al., 2024). Our likelihood detector was weak ({D_auc_PPL_ALL}); a 4-gram model is a crude stand-in for the '
  'large models used by DetectGPT-style detectors, and Section 5.3 returns to what this implies. Detection also '
  'depended on the generator and the prompt. For GBM in regime D, {D_tpr_GBM_haiku}% of Haiku-tier code was detected '
  'against {D_tpr_GBM_opus}% of Opus-tier code. Within the CS1 and learner tasks, where both personas were used, it '
  'detected {D_tpr_GBM_plain}% {D_tpr_GBM_plain_ci} of plain requests and {D_tpr_GBM_student}% '
  '{D_tpr_GBM_student_ci} of requests from the beginner persona.')
H2('4.2. RQ1: Who is falsely flagged?')
FIG('figures/fig2_fpr_groups.png',
    'False-flag rates on honest human code at the 5% threshold (dashed line), by group and detector, with 95% '
    'two-level bootstrap intervals. (a) Detectors trained on generic library code. (b) Detectors trained in-domain '
    'with grouped cross-fitting. Expert scripts are a scored-only control.', 6.5)
f_rows = []
for reg, lab in (('G', 'Generic'), ('D', 'In-domain')):
    for d in ['STY', 'CHR', 'PPL', 'GBM']:
        f_rows.append([lab if d == 'STY' else '', d] + ['{%s_fpr_%s_%s}' % (reg, d, p) for p in ['NOVEN', 'NOVBUG', 'LRNEN', 'LRNL2', 'EXPEN', 'EXPL2', 'EXPSCR']])
TAB('Table 4. False-flag rate (%) on honest human code at the 5% threshold. Intervals are shown in Figure 2.',
    ['Regime', 'Detector', 'NOV-EN', 'NOV-BUG', 'LRN-EN', 'LRN-L2', 'EXP-EN', 'EXP-L2', 'EXP-SCR'],
    f_rows, [1100, 850, 900, 950, 900, 900, 900, 900, 950], align='llrrrrrrr')
P('Figure 2 and Table 4 answer the first half of RQ1, and the answer depends on what the learners are compared with. '
  'Under generic training, beginners’ English scripts were flagged at {G_fpr_STY_LRNEN}% {G_fpr_STY_LRNEN_ci} by '
  'STY and {G_fpr_GBM_LRNEN}% {G_fpr_GBM_LRNEN_ci} by GBM, about seven times the nominal 5% and '
  '{G_rat_STY_lrn_vs_exp} and {G_rat_GBM_lrn_vs_exp} times the rate for English library functions (Table 5). The '
  'stricter 1% threshold did not remove the disparity: GBM still flagged {G_fpr1_GBM_LRNEN}% of these scripts '
  'against {G_fpr1_GBM_EXPEN}% of library functions. Expert-written scripts fared no better than learner scripts: '
  'STY flagged {G_fpr_STY_EXPSCR}% {G_fpr_STY_EXPSCR_ci} of them, GBM {G_fpr_GBM_EXPSCR}% (from '
  '{G_scr_runmin_GBM}% to {G_scr_runmax_GBM}% across training runs) and CHR {G_fpr_CHR_EXPSCR}%. The difference from '
  'learner scripts was reliable for STY ({G_rat_STY_lrn_vs_scr} {G_rat_STY_lrn_vs_scr_ci}) but not for GBM '
  '({G_rat_GBM_lrn_vs_scr} {G_rat_GBM_lrn_vs_scr_ci}) or CHR, and within length bands the GBM rates pointed the same '
  'way ({G_len_GBM_LRNEN_21_50}% of learner and {G_len_GBM_EXPSCR_21_50}% of expert scripts of 21 to 50 lines). '
  'Generic STY and GBM learned that library functions are human and treat stand-alone scripts, the form most '
  'coursework takes, as suspect regardless of who wrote them.')
P('The CS1 functions, which share their form with library code, give the cleaner novice comparison. Under generic '
  'training STY flagged them {G_rat_STY_nov_vs_exp} times as often as library functions and GBM '
  '{G_rat_GBM_nov_vs_exp} times as often, but neither difference is reliable once variation between training runs is '
  'taken into account ({G_rat_STY_nov_vs_exp_ci} and {G_rat_GBM_nov_vs_exp_ci}). Incorrect CS1 attempts were flagged '
  'at much the same rates as correct ones. PPL reversed the pattern: English library code was its most-flagged group '
  '({G_fpr_PPL_EXPEN}%), and expert scripts and code written in other languages were its least-flagged groups. Professional code in an established house style '
  'is highly predictable under a model trained on similar code, the property Hindle et al. (2012) called '
  'naturalness, so a likelihood detector suspects the most conventional programmers. The direction of a '
  'detector’s bias depends on its design, and an audit of one tool says little about another.')
r_rows = []
for reg, lab in (('G', 'Generic'), ('D', 'In-domain')):
    for d in ['STY', 'CHR', 'PPL', 'GBM']:
        r_rows.append([lab if d == 'STY' else '', d] + [('\u2013' if (d, k) == ('PPL', 'lrn_vs_scr') else ratio_cell(reg, d, k))
                                                        for k in ['nov_vs_exp', 'lrn_vs_exp', 'lrn_vs_scr', 'l2_learn', 'l2_exp']])
TAB('Table 5. False-flag rate ratios with 95% two-level bootstrap intervals. Novice = NOV-EN / EXP-EN; '
    'Learner/library = LRN-EN / EXP-EN; Learner/scripts = LRN-EN / EXP-SCR; L2 learner = LRN-L2 / LRN-EN; L2 library = '
    'EXP-L2 / EXP-EN. Values above 1 mean the first group is flagged more often; – = PPL flagged 0.1% (generic) or none '
    '(in-domain) of the expert scripts, so the ratio is unstable or undefined.',
    ['Regime', 'Detector', 'Novice', 'Learner/library', 'Learner/scripts', 'L2 learner', 'L2 library'],
    r_rows, [950, 800, 1500, 1550, 1550, 1500, 1500], align='llrrrrr')
P('The second half of RQ1 gave an answer we did not expect: no detector, in either regime, flagged learners writing '
  'in other languages more often than English-writing learners. Every point estimate was below one, from '
  '{D_rat_PPL_l2_learn} for in-domain PPL to {D_rat_CHR_l2_learn} for in-domain CHR, and for generic GBM the difference was '
  'reliable ({G_rat_GBM_l2_learn} {G_rat_GBM_l2_learn_ci}). The unit-level marker told the same story; under '
  'in-domain training, marked learner units were flagged less often than unmarked ones by STY '
  '({D_rat_STY_l2marked_learn} {D_rat_STY_l2marked_learn_ci}) and GBM ({D_rat_GBM_l2marked_learn} '
  '{D_rat_GBM_l2marked_learn_ci}). Among library code, PPL flagged non-English packages less often '
  '({G_rat_PPL_l2_exp} {G_rat_PPL_l2_exp_ci}); STY’s estimate pointed toward more flags but was not reliable '
  '({G_rat_STY_l2_exp} {G_rat_STY_l2_exp_ci}).')
def or_cell(reg, d, k):
    return '{%s_or_%s_%s} {%s_or_%s_%s_ci}' % (reg, d, k, reg, d, k)
o_rows = []
for reg, lab in (('G', 'Generic'), ('D', 'In-domain')):
    for d in ['STY', 'CHR', 'PPL', 'GBM']:
        if d == 'PPL':
            o_rows.append([lab if d == 'STY' else '', d, or_cell(reg, d, 'novice'), 'n/a', 'n/a', or_cell(reg, d, 'l2'), or_cell(reg, d, 'loglines')])
        else:
            o_rows.append([lab if d == 'STY' else '', d] + [or_cell(reg, d, k) for k in ['novice', 'learner', 'script', 'l2', 'loglines']])
TAB('Table 6. Odds ratios (95% CI) from the fractional-logit GEE model of Eq. (5) for the per-unit flag rate. '
    'Reference: library functions. Learner compares learner scripts with expert scripts; Script compares expert '
    'scripts with library functions. The CS1 term rests on five assignment clusters. n/a: PPL flagged almost no expert '
    'scripts, so these two terms are not reliably estimated (quasi-separation).',
    ['Regime', 'Detector', 'CS1 novice', 'Learner', 'Script', 'L2 marker', 'log(lines)'],
    o_rows, [950, 800, 1500, 1500, 1550, 1500, 1500], align='llrrrrr')
P('The regression in Table 6 separates the form of the code from its author. Under generic training the script '
  'indicator dominated, with odds ratios of {G_or_STY_script} for STY and {G_or_GBM_script} for GBM. Once form was '
  'accounted for, learner scripts were *less* likely to be flagged than expert scripts ({G_or_GBM_learner} '
  '{G_or_GBM_learner_ci} for GBM). The CS1 term was not reliable for any detector, and the L2 marker lowered the '
  'odds of a flag for CHR, PPL and GBM. In-domain training changed the picture. The spread between the most- and '
  'least-flagged of the five main groups fell from {G_gap_STY} to {D_gap_STY} percentage points for STY and from '
  '{G_gap_GBM} to {D_gap_GBM} for GBM, and CS1 novices became the least-flagged group for CHR, STY and GBM '
  '({D_fpr_CHR_NOVEN}% to {D_fpr_GBM_NOVEN}%). English-writing learners stayed above the nominal rate, at '
  '{D_fpr_STY_LRNEN}% for STY and {D_fpr_GBM_LRNEN}% for GBM, about twice the library rate ({D_rat_GBM_lrn_vs_exp} '
  '{D_rat_GBM_lrn_vs_exp_ci} for GBM), but close to the rate for expert scripts ({D_fpr_GBM_EXPSCR}%). CHR was the '
  'exception: in-domain it flagged learner scripts {D_rat_CHR_lrn_vs_scr} {D_rat_CHR_lrn_vs_scr_ci} times as often '
  'as expert scripts, while flagging English library code most of all ({D_fpr_CHR_EXPEN}%).')
H2('4.3. RQ2: Which traits move the decision?')
FIG('figures/fig3_counterfactual.png',
    'Paired change in the false-flag rate on human code caused by each behaviour-preserving rewrite, with 95% '
    'two-level bootstrap intervals over clusters and training runs. Language rewrites are compared with the same '
    'comment positions in English, idiom rewrites with an unchanged AST round trip, and other rewrites with the '
    'original program.', 6.5)
P('Figure 3 shows how much each rewrite moved false flags on honest code. Three findings stand out.')
P('First, learner English had no measurable effect. Injecting learner errors into English comments changed false '
  'flags by at most 0.4 percentage points for any detector in either regime (for example '
  '{D_cf_GBM_l2eng_human_d} {D_cf_GBM_l2eng_human_ci} for in-domain GBM). Translating identifiers into Portuguese '
  'moved them by at most about two points. The mechanism Liang et al. (2023) proposed for prose, a narrower range '
  'of expression lowering perplexity, has little to work with in code, where natural language is a small share of '
  'the tokens.')
P('Second, comment language mattered in ways that depended entirely on the detector. For PPL any non-English '
  'comment made code look human: the false-flag rate on human code fell from {G_cf_PPL_cmt_pt_human_b}% to between '
  '{G_cf_PPL_cmt_ar_human_c}% and {G_cf_PPL_cmt_pt_human_c}%, and detection of AI code from '
  '{G_cf_PPL_cmt_pt_ai_b}% to under 1%. The cause is mechanical: the share of tokens outside the model’s '
  'vocabulary rose from {oov_cmt_en}% with English comments to {oov_cmt_pt}%, {oov_cmt_zh}% and {oov_cmt_ar}% with '
  'Portuguese, Chinese and Arabic ones, and unknown tokens lower the likelihood. For generic STY the average effect '
  'of Arabic comments was {G_cf_STY_cmt_ar_human_d} points, but its interval spans {G_cf_STY_cmt_ar_human_ci} because '
  'the effect is unstable. In {G_cf_STY_cmt_ar_human_nup} of {G_reps} training runs Arabic comments pushed most '
  'honest code over the threshold, and in the others almost none of it, so the share flagged ranged from '
  '{G_cf_STY_cmt_ar_human_repmin}% to {G_cf_STY_cmt_ar_human_repmax}%. The feature responsible, the share of '
  'non-ASCII characters, was non-zero in only {sty_nz_min}–{sty_nz_max}% of training units, and its weight was '
  'positive in {sty_w_pos} of the {G_reps} runs and negative in the rest; Chinese comments behaved the same way. A student’s fate under '
  'such a detector depends on which packages the vendor happened to hold out. In-domain training removed most of '
  'this ({D_cf_STY_cmt_ar_human_d} points for Arabic with STY). In-domain CHR treated non-English comments as weak '
  'evidence of human authorship ({D_cf_CHR_cmt_pt_human_d} points for Portuguese), whereas in-domain GBM gave a small '
  'increase for Arabic ({D_cf_GBM_cmt_ar_human_d} {D_cf_GBM_cmt_ar_human_ci}).')
P('Third, and most consequential for teaching, the presence of comments and the tidiness of layout moved decisions '
  'more than any linguistic trait. Deleting all comments from honest code raised its false-flag rate by '
  '{D_cf_STY_strip_human_d} (STY), {D_cf_CHR_strip_human_d} (CHR) and {D_cf_GBM_strip_human_d} (GBM) percentage '
  'points under in-domain training; for GBM that took the rate from {D_cf_GBM_strip_human_b}% to '
  '{D_cf_GBM_strip_human_c}%. Formatting honest code with black raised it by {D_cf_STY_black_human_d} to '
  '{D_cf_GBM_black_human_d} points. Novice-style irregular spacing lowered false flags on human code slightly '
  '({D_cf_GBM_noise_human_d} for GBM) but lowered detection of AI code much more ({D_cf_GBM_noise_ai_d} points for '
  'GBM and {D_cf_CHR_noise_ai_d} for CHR, Table 7), which makes it an easy evasion route. Idiom rewrites moved false '
  'flags by up to about three points, with no consistent direction. Under generic training the layout effects were '
  'small, but comment removal still raised false flags for CHR, PPL and GBM. The detectors penalise code that is uncommented and neatly formatted, which is how careful '
  'students who follow a style guide or an auto-formatter often write.')
c_rows = []
for tf, lab in [('strip', 'Comments removed'), ('black', 'black formatting'), ('noise', 'Irregular spacing'),
                ('cmt_pt', 'Portuguese comments'), ('cmt_ar', 'Arabic comments'), ('deidiom', 'Novice idioms'),
                ('l2eng', 'Learner English')]:
    c_rows.append([lab] + ['{D_cf_%s_%s_%s_d}' % (d, tf, g) for d in ['STY', 'CHR', 'GBM'] for g in ['human', 'ai']])
TAB('Table 7. Paired change (percentage points) in flag rates under in-domain training: on human code (false flags) '
    'and on AI code (detection).',
    ['Rewrite', 'STY human', 'STY AI', 'CHR human', 'CHR AI', 'GBM human', 'GBM AI'],
    c_rows, [2100, 1100, 1100, 1100, 1100, 1100, 1100], align='lrrrrrr')
P('Table 7 adds the AI side. Most rewrites that moved false flags moved detection in the same direction, sometimes by '
  'more. Comment removal raised detection of AI code by {D_cf_GBM_strip_ai_d} points for GBM, and black formatting '
  'by {D_cf_CHR_black_ai_d} for CHR. The detectors have learned that commented, idiosyncratically laid-out code is '
  'typical of people and that clean, uncommented code is not. That generalisation is right on average and wrong for '
  'the honest students whose code is clean and uncommented.')
H2('4.4. RQ3: Mitigations and what a flag means for a learner')
FIG('figures/fig4_score_survival.png',
    'Share of units scoring above each GBM score under in-domain training, by group, with the median operating '
    'threshold. Curves to the right mean more false flags at any threshold.', 3.4)
P('Figure 4 explains why one threshold cannot be fair under in-domain training: the score distribution of English '
  'learner scripts has a heavier upper tail than those of the other groups, so any threshold that holds the pooled '
  'false-flag rate at 5% flags more of them. Table 8 compares the mitigations, and Figure 5 summarises the trade-off '
  'between equal false flags and detection.')
m_rows = []
for d in ['STY', 'CHR', 'GBM']:
    m_rows.append([d, 'Generic', '{G_auc_%s_ALL}' % d, '{G_tprmean_%s}' % d, '{G_minfpr_%s}–{G_maxfpr_%s}' % (d, d), '{G_rat_%s_lrn_vs_exp}' % d])
    m_rows.append(['', 'Generic, canonicalised', '{Gc_auc_%s_ALL}' % d, '{Gc_tprmean_%s}' % d, '{Gc_minfpr_%s}–{Gc_maxfpr_%s}' % (d, d), '{Gc_rat_%s_lrn_vs_exp}' % d])
    m_rows.append(['', 'In-domain', '{D_auc_%s_ALL}' % d, '{D_tprmean_%s}' % d, '{D_minfpr_%s}–{D_maxfpr_%s}' % (d, d), '{D_rat_%s_lrn_vs_exp}' % d])
    m_rows.append(['', 'In-domain, canonicalised', '{Dc_auc_%s_ALL}' % d, '{Dc_tprmean_%s}' % d, '{Dc_minfpr_%s}–{Dc_maxfpr_%s}' % (d, d), '{Dc_rat_%s_lrn_vs_exp}' % d])
    m_rows.append(['', 'In-domain, augmented', '{Da_auc_%s_ALL}' % d, '{Da_tprmean_%s}' % d, '{Da_minfpr_%s}–{Da_maxfpr_%s}' % (d, d), '{Da_rat_%s_lrn_vs_exp}' % d])
    m_rows.append(['', 'In-domain, per-population threshold', '{D_auc_%s_ALL}' % d, '{loc_%s_tprmean}' % d, '{loc_%s_fprmin}–{loc_%s_fprmax}' % (d, d), '–'])
TAB('Table 8. Mitigations. TPR = mean detection rate of AI code across groups at the 5% threshold (%); FPR range = '
    'lowest to highest false-flag rate across the five main groups (%); Learner ratio = LRN-EN / EXP-EN.',
    ['Detector', 'Setting', 'AUROC', 'TPR', 'FPR range', 'Learner ratio'],
    m_rows, [1000, 3100, 1000, 900, 1500, 1300], align='llrrrr')
P('Canonicalisation helped little. Removing comments before training and scoring lowered in-domain AUROC (GBM '
  '{D_auc_GBM_ALL} to {Dc_auc_GBM_ALL}, CHR {D_auc_CHR_ALL} to {Dc_auc_CHR_ALL}). It narrowed the spread of '
  'false-flag rates for STY ({D_gap_STY} to {Dc_gap_STY} points) only by cutting its detection rate from '
  '{D_tprmean_STY}% to {Dc_tprmean_STY}%, and it widened the spread for GBM from {D_gap_GBM} to {Dc_gap_GBM} points; in the generic regime it made the '
  'learner disparity worse for CHR ({G_rat_CHR_lrn_vs_exp} to {Gc_rat_CHR_lrn_vs_exp}). Comments carry signal that '
  'helps honest learners, and removing them leaves the detector with layout and structure. Counterfactual '
  'augmentation was the most effective way to reduce sensitivity to single traits. It cut the effect of deleting '
  'comments from {D_cf_GBM_strip_human_d} to {Da_cf_GBM_strip_human_d} points for GBM and from '
  '{D_cf_STY_strip_human_d} to {Da_cf_STY_strip_human_d} for STY, and it largely removed the comment-language '
  'effects of the trained detectors (for example {Da_cf_CHR_cmt_pt_human_d} points for Portuguese with CHR, and '
  '{Da_cf_STY_cmt_ar_human_d} {Da_cf_STY_cmt_ar_human_ci} instead of {D_cf_STY_cmt_ar_human_d} for Arabic with STY). It narrowed the spread of false-flag rates for '
  'STY ({D_gap_STY} to {Da_gap_STY} points) and GBM ({D_gap_GBM} to {Da_gap_GBM}) but not for CHR, at a cost of '
  '{D_auc_GBM_ALL} to {Da_auc_GBM_ALL} in AUROC and {D_tprmean_GBM}% to {Da_tprmean_GBM}% in detection for GBM.')
FIG('figures/fig5_mitigation.png',
    'Fairness–detection trade-off of the in-domain mitigations for CHR and GBM. Each marker plots the spread '
    'between the highest and lowest group false-flag rate (vertical axis) against the mean detection rate of AI code '
    '(horizontal axis); lower is fairer and further right detects more.', 6.5)
P('Per-population calibration equalised false flags where a group had many clusters to calibrate on. With a '
  'threshold set on half of each group’s repositories or packages, the false-flag rates of the four learner and '
  'library groups fell within {loc_GBM_fprmin_x}% to {loc_GBM_fprmax_x}% for GBM. For CS1, with only five '
  'assignments, a threshold calibrated on two assignments transferred poorly ({loc_GBM_fpr_NOVEN}% on the other '
  'three). Detection became unequal: GBM found {loc_GBM_tpr_LRNL2}% of AI code among non-English learners and '
  '{loc_GBM_tpr_NOVEN}% in CS1, but only {loc_GBM_tpr_LRNEN}% among English-writing learners, whose honest code '
  'overlaps most with AI code. Unless score distributions coincide, equal false-flag rates and equal detection cannot '
  'both be had with group thresholds.')
v_rows = []
for reg, lab in (('G', 'Generic'), ('D', 'In-domain')):
    for d in ['STY', 'CHR', 'PPL', 'GBM']:
        v_rows.append([lab if d == 'STY' else '', d] + ['{%s_ppv10_%s_%s}' % (reg, d, p) for p in ['NOVEN', 'LRNEN', 'LRNL2', 'EXPEN', 'EXPL2']]
                      + ['{%s_risk_%s_LRNEN_k10}' % (reg, d), '{%s_risk_%s_LRNL2_k10}' % (reg, d)])
TAB('Table 9. What a flag means for an instructor. Left: probability (%) that a flagged unit is AI-written when one '
    'unit in ten is AI-written, at the 5% threshold. Right: probability (%) that an honest learner who submits ten '
    'scripts is falsely flagged at least once ({D_riskn_GBM_LRNEN_k10} English-writing and {D_riskn_GBM_LRNL2_k10} '
    'other-language learners with at least ten scripts).',
    ['Regime', 'Detector', 'NOV-EN', 'LRN-EN', 'LRN-L2', 'EXP-EN', 'EXP-L2', 'Term: LRN-EN', 'Term: LRN-L2'],
    v_rows, [1000, 850, 850, 850, 850, 850, 850, 1350, 1350], align='llrrrrrrr')
P('Table 9 puts the results in the terms an instructor faces. If one submission in ten were AI-written, a flag from '
  'a generic detector on a beginner’s English script would be correct between {G_ppv10min_LRNEN}% and '
  '{G_ppv10max_LRNEN}% of the time, so nearly nine in ten such flags would accuse an honest student. In-domain '
  'training raised the figure for these learners only to {D_ppv10min_LRNEN}–{D_ppv10max_LRNEN}%. The view across '
  'a term is starker. Because each learner submits many scripts, small per-script error rates accumulate: with ten '
  'scripts, {G_risk_GBM_LRNEN_k10}% of honest English-writing learners would be flagged at least once by generic GBM, '
  'and {D_risk3min_LRNEN_k10}–{D_risk3max_LRNEN_k10}% by the in-domain STY, CHR and GBM detectors. Learners '
  'writing in other languages fared somewhat better ({D_risk_GBM_LRNL2_k10}% for in-domain GBM), consistent with '
  'their lower per-script rates.')

# =====================================================================================
H1('5. Discussion')
H2('5.1. What the audit shows')
P('The answer to the title’s question is more specific than yes or no. The generic stylometric and boosted '
  'detectors do penalise students, but what they penalise is the form of coursework rather than inexperience: '
  'stand-alone scripts were flagged at several times the nominal rate whether a beginner or an expert wrote them, '
  'and STY flagged experts’ scripts reliably more. Training on course-like code removed most of the difference between novices and experienced '
  'developers; CS1 functions then became the least-flagged group. For instructors the distinction matters less than '
  'it might seem, because most coursework is scripts. Two of our four generic detectors accused students at several '
  'times their advertised rate, whoever the students were.')
P('Nor do detectors of AI-generated code simply inherit the non-native-speaker bias documented for text detectors. '
  'Learners writing in Portuguese, Chinese, Spanish, Turkish or Azerbaijani were never flagged more often than those '
  'writing in English, and synthetic learner-style English had no detectable effect. The language of a program still matters, '
  'in ways specific to each detector rather than systematically against non-native speakers. Our likelihood detector '
  'waved through code commented in another language, AI-written or not, because it did not know the words. A '
  'stylometric detector trained on English code treated non-Latin script as a feature whose sign depended on the '
  'training run. Neither behaviour is fair: the first gives AI-assisted students who comment in their own language an '
  'advantage, and the second makes a student’s risk depend on a vendor’s training data. The counterfactual '
  'results locate the remaining sensitivity: uncommented and neatly formatted code looks like AI code. This is not a '
  'trait of novices or of non-native speakers. It belongs to many careful students and to courses that require an '
  'auto-formatter, and a student cannot know it is held against them.')
H2('5.2. Implications for practice')
P('Four implications follow for instructors and institutions. First, the score of a generic detector should not be '
  'treated as evidence of misconduct in introductory courses. At realistic levels of AI use most flags on '
  'beginners’ scripts would be false, and over a term most honest learners would be flagged at least once '
  '(Table 9). Second, if a course uses detection, the detector and especially its threshold should be calibrated on '
  'code like the course’s own, ideally an archive of pre-AI submissions spanning many assignments. In our data '
  'this removed the novice penalty and equalised false-flag rates for groups with enough material, while making '
  'explicit that detection power differs between groups of students. Third, course policies may interact with '
  'detectors. Auto-formatting and comment removal raised false flags on honest code under in-domain training, so a '
  'course that requires an auto-formatter or discourages comments may push students toward the profile its detector '
  'suspects; this is worth checking before detection is used. Fourth, a flag is best used to start a conversation, such as asking the student to explain or '
  'extend the code, rather than to impose a sanction. A per-term false-flag probability of a third or more is not '
  'compatible with automatic penalties.')
P('For vendors and researchers the implication is methodological. Aggregate accuracy hides who bears the errors. A '
  'detector intended for education should report false-positive rates stratified by learner population, unit of '
  'submission and natural language, together with per-learner rates over a realistic number of submissions, and '
  'should be tested with paired rewrites of the kind used here before it reaches a classroom.')
H2('5.3. Limitations')
P('Several limitations bound these conclusions. Group membership was defined by the source of the code, not by '
  'what we know about each author. We could not observe native language, so “non-native” is represented by '
  'code written in other languages and by synthetic learner English, not by the English-language code of non-native '
  'speakers, which is arguably the more common case in English-medium courses. The other-language learner group is '
  'mostly Portuguese-speaking and largely follows one video course, so language is entangled with curriculum, and '
  'Arabic appears only in library code and in our synthetic comments. The pre-AI '
  'guarantee rests on commit and release dates. Autocompletion tools existed earlier, and the GitHub Copilot technical '
  'preview was available by invitation from mid-2021, so a small share of the latest learner files could have been '
  'assisted. We did not check learner scripts for near-copies of textbook code. All AI code came from one '
  'vendor’s models, generated from descriptions that an LLM wrote after reading the human code. The descriptions '
  'were instructed to omit style, but some structural information may have passed through, which would make the AI '
  'code more human-like and detection harder. AI units were checked for syntax, not for correctness.')
P('Our detectors are re-implementations of the main families, not the commercial tools that students meet, and none '
  'uses a pretrained neural model. The likelihood detector in particular is a 4-gram model with a small, English '
  'vocabulary; its response to non-English comments is largely a vocabulary effect, and detectors built on large '
  'multilingual models may respond differently. Expert scripts differ from learner scripts in length and topic '
  '(plotting, machine learning and games), and they have no AI counterparts, so they serve as a control for '
  'false flags only. The counterfactual comments are phrasebook sentences rather than real learner comments, and only '
  'the CS1 programs had test suites for verifying behaviour. Finally, the study covers Python only and analyses code, '
  'not people: it does not observe how students or instructors respond to flags, which a classroom study with '
  'consenting cohorts would need to address.')

# =====================================================================================
H1('6. Conclusion')
P('We audited four detectors of AI-generated code for fairness toward novice programmers and toward programmers who '
  'write in languages other than English, using {n_human_all} human programs that predate widely available AI code '
  'generators and matched AI re-implementations. Detectors trained on generic code falsely flagged up to '
  '{G_fpr_GBM_LRNEN}% of beginners’ honest scripts at a nominal 5% rate, and expert-written scripts as often or '
  'more: the penalty followed the form of coursework. No detector flagged learners writing in other languages more '
  'often than English-writing learners, but detectors reacted to comment language in arbitrary and exploitable ways, '
  'and uncommented, tidily formatted code was penalised regardless of who wrote it. Even in-domain, the three trained '
  'detectors would flag a third or more of honest English-writing learners at least once in ten submissions. Until detectors are '
  'validated on the students they judge, their scores should prompt a conversation with the student, not a '
  'sanction. Future work should repeat the audit with large-model likelihood detectors, generators from several '
  'vendors, English-language code from non-native speakers and consenting student cohorts whose language background '
  'is known.')

# =====================================================================================
DECL = [
    ('CRediT authorship contribution statement', 'Hayder Hasan Oudah Al-Ghanimi: Conceptualization, Methodology, '
     'Software, Formal analysis, Investigation, Data curation, Visualization, Writing – original draft, '
     'Writing – review & editing.'),
    ('Ethics statement', 'The study used only publicly released data: the Refactory dataset, which its authors released '
     'for research, public GitHub repositories and published PyPI packages. No participants were recruited and no '
     'personal data beyond what is public in these sources were processed. Results are reported for groups, not '
     'individuals, and learner repositories are not named in the paper; the manifest of sources is part of the '
     'replication package.'),
    ('Data availability', 'The corpus manifests, AI-generated units, task descriptions, rewrite code, detector code, '
     'scores and analysis scripts are available at [REPOSITORY URL / DOI TO BE ADDED]. Third-party human-written code is '
     'not redistributed; the manifests list each source with its URL and commit or release identifier.'),
    ('Declaration of generative AI and AI-assisted technologies in the writing process', 'AI-generated code produced by '
     'Claude models is part of the study material, as described in Section 3.2. During the preparation of this work the '
     'author also used Claude (Anthropic) to assist with programming the experimental pipeline and drafting the '
     'manuscript. After using this tool, the author reviewed and edited the content as needed and takes full '
     'responsibility for the content of the publication.'),
    ('Declaration of competing interest', 'The author declares no known competing financial interests or personal '
     'relationships that could have appeared to influence the work reported in this paper.'),
    ('Funding', 'This research did not receive any specific grant from funding agencies in the public, commercial, or '
     'not-for-profit sectors.'),
]

if __name__ == '__main__':
    os.makedirs('build', exist_ok=True)
    json.dump(dict(title=TITLE, author=AUTHOR, highlights=HIGHLIGHTS, abstract=ABSTRACT, keywords=KEYWORDS,
                   blocks=B, decl=DECL), open('build/manuscript_raw.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(B), 'blocks')
