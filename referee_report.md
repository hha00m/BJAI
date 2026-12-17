# Referee report: "Do AI-Generated Code Detectors Penalize Novice and Non-Native Programmers? A Fairness Audit"

Target journal: Computers & Education (Elsevier). This is an independent pre-submission review. I checked the manuscript (build/manuscript.txt and the PDF page images) against the code (*.py), the stored results (results/metrics.json, results/paper_numbers.json, run logs) and refs/refs.json.

## Overall recommendations

| Referee | Focus | Recommendation |
|---|---|---|
| R1 | Methods | **Major revision.** The design is careful: grouped cross-fitting, test-suite-checked rewrites and per-unit flag averaging. But the headline novice result is confounded with unit type (scripts vs functions), the intervals leave out training-resample variance (the dominant source of variation), and one of the four advertised mitigations was never run. |
| R2 | Empirical (hostile) | **Major revision.** 70 of the 73 numbers I checked match the stored results exactly. The failures are elsewhere: one abstract claim is contradicted by a stored value that the paper omits (PPL PPV), there is one false "no reliable effect" statement, there are over-claims about the "non-native" construct and the PPL detector, and two citations are misrepresented. The detectors are near chance under the generic regime, so external validity is weak. |
| R3 | Presentation, C&E audience | **Major revision (risk of desk rejection on scope).** The paper reads as an ML audit with an education wrapper. The paper has placeholders and a dangling reference to "supplementary results" that do not exist. One highlight is over the length limit. Fig. 5 is confusing. Statistical terms are not explained for educators. |

Editor-level summary: the question is important and the work is mostly reproducible. As it stands, though, it would probably draw a major revision at best. There is a real desk-reject risk on scope (technical audit, no learners or instructors involved) and on the missing mitigation results.

---

## MAJOR issues

**M1. A promised mitigation (counterfactual augmentation, regime Da) has no results.** (Abstract "four mitigations" via contribution 4, l. 83; Sect. 3.7 l. 283–285; Fig. 1 box "counterfactual data augmentation"; l. 424 "reported in the supplementary results".)
`results/run_Da.log` stops at `Da 1 PPL`. GBM rep 1 never finished, there is no "done Da", and no `scores_Da.npz` exists, so `metrics.json` has no `Da` key. No supplement exists either. Fig. 1's caption says "three mitigations" while the text says four.
*Fix:* either finish the Da run (2 reps × 4 detectors) and add it to Table 8 and Fig. 5, or remove augmentation from the abstract, contributions, Fig. 1, Sect. 3.7 and l. 424. Make the mitigation count consistent everywhere. Never cite a supplement that does not exist.

**M2. The "novice penalty" headline is mostly a script-vs-function effect under a function-only training set.** (Abstract l. 19–20; Highlight 2; Sect. 4.2 l. 316–327; Sect. 5.1 l. 458–461 "The novice penalty is real and large".)
The generic detectors were trained and calibrated on library *functions* only (run_audit.py, regime G). LRN-EN is the only population of *scripts*, and in the GEE `learner` is perfectly collinear with `script` (analyze.py builds a `script` column but cannot use it). Under G, GBM flags 38.6% of human LRN-EN scripts and detects only 45% of AI LRN-EN scripts (`G_tpr_GBM_LRNEN` = 45). In other words it is close to a "this is a script" detector, so the 38.6% says little about novices. The clean novice comparison is CS1 functions vs library functions. That comparison is 2.69 (STY) and 1.78 (GBM) unadjusted, and it is **not reliable after adjustment** for any detector in either regime (Table 6, CS1 column; G STY 1.31 [0.56, 3.07], G GBM 1.44 [0.67, 3.07]). Sect. 5.1's "real and large" therefore over-claims.
*Fix:* (a) Add an expert-*script* control group from before 2022: for example, `scripts/`, `examples/` or `tools/` directories of the same PyPI packages, or professional gists. That separates unit type from expertise and lets you put `script` into the GEE. (b) Reword the abstract, highlights and Sect. 5.1 so the large disparity is attributed to the unit and domain shift of generic tools, and the novice-specific effect is reported as small and imprecise. (c) Report generic TPR next to FPR for learner scripts.

**M3. Confidence intervals leave out training-resample variability, which is the largest source of variation.** (Sect. 3.5 l. 242–244; Eq. 6 / Algorithm 1; Fig. 2, Fig. 3, Tables 5 and 7.)
In `fpr_stats` and in the counterfactual block of analyze.py, flags are first *averaged over repetitions* and then bootstrapped over units or clusters. The intervals therefore reflect sampling of units only, conditional on the averaged model. The Arabic-comment result shows why this matters. For generic STY the paired change is +37.7 [+36.7, +38.7], yet the per-resample flag rates are 87.2, 5.4, 88.5, 4.4 and 87.2% (metrics.json `G.cf.STY["cmt_ar|human"].rep_cf`). An interval of ±1 pp around an effect whose sign flips between resamples is misleading. The counterfactual bootstrap also resamples units rather than clusters, which ignores repository and package dependence.
*Fix:* use a two-level bootstrap (training resample × cluster), or report between-resample SD and range next to every FPR, ratio and Δ. Bootstrap counterfactual pairs by cluster. With 5 generic resamples this is cheap. Consider 10 or more resamples for G, given how unstable the Arabic and Chinese effects are.

**M4. The "non-native" construct does not match the evidence.** (Title; Abstract l. 20–22; Highlight 3; Sect. 5.1 l. 447–450; Conclusion l. 509–510.)
The text-detector bias the paper sets out to test (Liang et al.) concerns non-native speakers *writing English*. The LRN-L2 group writes comments, identifiers and strings in Portuguese, Chinese and so on, which is non-English code, not non-native English. The only test of non-native *English* is `l2eng`. That rewrite injects three synthetic error patterns (article omission, dropped -s, a few misspellings) into existing English comments. It applies to just 17% of units (622 human units) and leaves the code untouched. A null result from such a weak manipulation cannot support "the non-native penalty known from text detectors did not appear". The LRN-L2 vs LRN-EN contrast is also confounded with curriculum and task: the L2 group is mostly Portuguese-language course repositories with different exercise sets.
*Fix:* reframe the title and claims around *non-English-language* code. Present `l2eng` as a limited probe. If possible, add a real non-native-English learner sample, for example English-commented learner repositories from non-anglophone countries, identified by profile location or by detectable L1 transfer. Discuss task and curriculum as a confound for LRN-L2.

**M5. The generic detectors are too weak to stand in for what instructors use, and the PPL conclusions are artefacts of its English-only vocabulary.** (Table 3; Sect. 4.1 l. 298–304; Sect. 4.3 l. 377–381; Sect. 5.1 l. 451–452.)
Generic AUROC is 0.54–0.64, and PPL is below chance on CS1 code (0.38). A C&E referee will ask whether false-flag disparities from detectors this close to chance tell us anything about the tools in classrooms. For PPL, `lm_tokens` lower-cases ASCII words and turns every non-ASCII character into its own token. The LM is trained only on the English CPython stdlib, so Portuguese, Chinese and Arabic comment tokens are almost all `<unk>` and get near-floor probability. "Any non-English comment made code look human" (l. 377–381) and "a likelihood detector waves through any code commented in another language" (l. 451–452) are guaranteed by the tokenizer. They are not a property of likelihood detectors, and modern multilingual LLM-based detectors may behave differently.
*Fix:* add at least one pretrained detector that runs on CPU. Options: a CodeBERT or GPTSniffer-style fine-tuned classifier, or a Binoculars or DetectCodeGPT-style score from a small multilingual code LM (about 350M parameters). Alternatively, run a snapshot of one public or commercial tool on a fixed subset. Restrict the PPL language claims to "an n-gram likelihood detector with an English vocabulary", and remove the general statement in Sect. 5.1.

**M6. The abstract's "at most 14%" claim is contradicted by a stored number that Table 9 leaves out.** (Abstract l. 27–28; Table 9; Sect. 4.4 l. 438–441.)
Table 9 drops PPL without saying so. The stored generic PPL value on learner scripts is `G_ppv10_PPL_LRNEN` = 15%. That exceeds "at most 14%" for "a generic detector's flag on a beginner's script".
*Fix:* add PPL rows to Table 9 and change the abstract to "at most 15%", or else explicitly restrict the claim to the three trained detectors.

**M7. A statement contradicts Table 6.** (Sect. 4.2 l. 353–354: "Under in-domain training no group effect was reliable after adjustment except that CHR flagged CS1 functions less.")
Table 6 shows in-domain PPL learner OR = 0.32 [0.16, 0.63], which is reliable. The L2 marker is also reliable for in-domain CHR (0.53 [0.32, 0.89]), GBM (0.54 [0.30, 0.96]) and PPL (0.06 [0.01, 0.26]).
*Fix:* "…except that CHR flagged CS1 functions less (0.04) and PPL flagged learners less (0.32); the L2 marker lowered the odds for CHR, PPL and GBM."

**M8. The per-course calibration is per *population* rather than per course, and its split leaks within clusters.** (Sect. 3.7 l. 285–288; Sect. 4.4 l. 429–433; Highlight 5; Sect. 5.2 l. 471–474.)
In analyze.py, `local` thresholds come from a random half of a pool's *units*. Scripts from the same repository therefore appear in both the calibration and the evaluation half, which flatters the equalised FPRs (4.9–6.7%). LRN-EN is 35 learners' repositories, not a course. Only NOV-EN (one course, five assignments) matches what the text describes.
*Fix:* split by cluster (repository, package or assignment), and call the mitigation "population-specific calibration" outside NOV-EN. Report the uncertainty of a 95th-percentile threshold estimated from a few hundred units. Add the practical caveat that a course needs a pre-2022 archive drawn from a comparable curriculum.

**M9. A citation is misrepresented and the impossibility result is misattributed.**
- Hoq et al. (2024), cited at l. 128, 196 and 307–308: the text says impersonating a novice "made detection harder" and "helps AI code pass as human". The verified finding only says the impersonation condition "was also tested". *Fix:* check the paper. If it does not report lower detection, describe your own persona result as new. Note that it holds within pools in my re-analysis (in-domain GBM TPR plain vs student: NOV-EN 38.0 vs 27.4, LRN-EN 41.8 vs 38.3, LRN-L2 62.5 vs 51.8), but it needs CIs. Pooled, it is confounded, because "plain" includes all library AI code.
- Chouldechova (2017), cited at l. 434: "equal error rates for honest students and equal protection against cheating cannot both be had … as Chouldechova (2017) showed". Chouldechova's result is error-rate balance vs *predictive parity* under different base rates. Equal FPR together with equal TPR is equalised odds, which is attainable, for example with group-specific randomised thresholds (Hardt et al., 2016). *Fix:* attribute the observed trade-off to your data and the score overlap. Cite Chouldechova only for the PPV point.
- Lau & Guo (2023) and Prather et al. (2023), cited at l. 479–480 for "emphasis on assessment design over policing": the verified finding for Lau & Guo is that short-term anti-cheating measures were common. *Fix:* soften the claim or cite actual guidance documents.

**M10. Scope and framing for Computers & Education.** (Whole paper; Sect. 1 and 5.2.)
The paper involves no learners, instructors or educational outcome. C&E regularly desk-rejects primarily technical studies. The educational contribution sits in the PPV translation and four practice bullets.
*Fix:* (a) Add a per-learner analysis, which the data already support because LRN repositories are individual learners with up to 40 scripts. Report the share of learners with at least one false flag over a term-like sequence of k submissions at the observed FPRs. That number is what an instructor and integrity panel would act on, and it will be striking. (b) Expand Sect. 5.2 into concrete policy guidance: evidence thresholds, a process for flagged students, style-guide interactions, communication to students. Tie it to the integrity-policy literature. (c) Consider ACM TOCE, Computer Science Education or IEEE TLT as fallbacks, and say this in the cover letter if C&E is a stretch.

---

## MINOR issues

1. **Data availability placeholder** (l. 528): "[REPOSITORY URL / DOI TO BE ADDED]". Add a DOI before submission. Check licences, because some learner repositories may have no licence, and redistributing their code needs a statement.
2. **Highlight 2 is 90 characters.** Elsevier's limit is 85 including spaces. Suggested rewording: "Generic detectors flagged up to 38.6% of beginners' honest scripts at a 5% target" (82).
3. **The idiom fix came after the audit, not before** (l. 270–272: "restricted accordingly before the audit was run"). analyze.py drops `idiom` variants "produced before the accumulator-reuse fix". 73 of 218 idiom variants in `work/variants.jsonl` are stale and were scored, then removed post hoc. *Fix:* describe what actually happened, or regenerate and rescore the idiom variants.
4. **Software version mismatch:** the text says black 26.10.1, but the installed version is black 26.5.1. Also report that Dc ran 2 repetitions with 2 inner folds, against 3 and 3 for D (run_audit.py `3 if REGIME == "D" else 2`).
5. **Table 2, "Preserved" for ids_pt / ids_en:** it shows "639/639", but the stored values are ids_pt 639/639 and ids_en 3/3. Report both. Also say the 7,643 checks include the two controls (cmt_en, rt) and cover only CS1 functions; AI units and scripts were never executed.
6. **"Thirteen behaviour-preserving rewrites"** (l. 79): this counts the two controls. Say "eleven rewrites and two controls".
7. **"Every human unit predates public code assistants"** (l. 158): TabNine and Kite (2018–19) and the Copilot technical preview (June 2021) were public. Say "predates widely available LLM code generation".
8. **"Each paired with AI re-implementations"** (contribution 1): only 1,140 sampled tasks were re-implemented, about 30% of human units. Say "a stratified sample of tasks".
9. **AI generation realism** (Sect. 3.2): each request was answered inside a batch of 36 by one agent writing files, not in independent chat sessions. Decoding settings and model identifiers (including "Fable") are not given. Real submissions are often edited AI output. State this, and list exact model IDs and dates.
10. **Describer leakage** (Sect. 3.2 and 5.3): the describer saw the human code and wrote in its language, and the CS1 AI was generated from official statements. That is acknowledged, but quantify it: for example, report a similarity check (char-n-gram cosine or AST edit distance) between each AI unit and its source human unit, compared with random pairs.
11. **Learner data quality:** repositories that follow Python Crash Course or Automate the Boring Stuff may contain transcribed book code. Run a near-duplicate check across repositories and against the books' example code, and report how many were removed. Only exact whitespace-insensitive duplicates were removed (build_corpus.py `norm_key`).
12. **Over-generalisation in Sect. 5.1** (l. 453–454): "Lexical and boosted detectors trained on course-like code learn that other languages signal a human author". In-domain GBM treats Arabic comments as AI evidence (+1.2 [+0.8, +1.6] human; +2.9 AI), and Chinese has no effect (−0.1 [−0.5, +0.3]).
13. **"Generic tools flagged a third of beginners' honest scripts"** (l. 459–460): this is true for 2 of 4 detectors. CHR flagged 12.5% and PPL 3.6%.
14. **"Novice and expert idioms had small effects"** (l. 396–397): in-domain STY de-idiom is −3.1 [−4.8, −1.6], the same size as the STY black effect (+3.1) that the paper treats as consequential. Be consistent.
15. **Policy inference from rewrites** (l. 397–398, 474–476): "how careful students who follow a style guide … often write" and "requiring an auto-formatter … raised false flags in our experiments". The experiments manipulated code, not course policy, and careful students usually *do* comment. In the generic regime, black changed flags by only +0.5 to +1.3 pp. Qualify the claim by regime and phrase it as a hypothesis.
16. **Canonicalisation reporting is selective** (l. 421–422): the text reports that CHR's learner ratio worsened (1.91 → 5.60) but omits that GBM's improved (10.77 → 8.14).
17. **Multiplicity:** "reliable difference" is used across about 64 ratio CIs and 32 GEE CIs with no adjustment. Add a sentence, or use simultaneous intervals for the key contrasts.
18. **In-domain L2-learner ratio "stayed below one"** (l. 362–363): the CIs for CHR (0.70 [0.33, 1.44]) and GBM (0.58 [0.27, 1.13]) include 1. Say so.
19. **NOV-EN bootstrap:** units are resampled within assignment, but 361 students contributed to five assignments, so the CIs are too narrow. The paper discloses this; add it to the limitations.
20. **Inner-CV detail** (run_audit.py): in regime D's inner GroupKFold, all TRAIN units share the group id −1, so one inner fold holds the entire TRAIN pool. Mention this or fix it.
21. **Fig. 5:** each panel has three markers on a "gap" axis, plus grey "range" segments that float apart from the markers. The caption says the grey line spans the lowest to highest group rate, which is a different quantity from the axis. The truncated axes (36–41%) exaggerate differences. Replace it with a compact table, or a min–max range plot with TPR on x.
22. **Fig. 4** omits Library (non-English). The "median operating threshold" is approximate because D thresholds vary by fold (0.48–0.62 for GBM rep 0). Say so.
23. **Group labels are inconsistent:** NOV-EN / LRN-EN / EXP-EN in the tables, "CS1 novice / Learner (English) / Library (English)" in the figures, and "beginners", "learners" and "novices" in the prose. Choose one scheme and add a legend line under Table 1.
24. **Accessibility for educators:** AUROC, TPR, GEE, fractional logit, odds ratio, cluster bootstrap, TF-IDF and SVD are used without plain-language glosses. Add a short "Reading the results" box (one sentence each), and turn Table 6 into an appendix with a plain summary in the text.
25. **Dasgupta & Hill (2017)** (l. 137–139): the inference "which suggests that many write code that mixes their own language" does not follow from a Scratch repertoire finding. The verified source is a blog summary, so check it against the paper.
26. **Pratama (2025)**: "a similar gap" overstates a single-tool study of 72 abstracts. Say "a smaller study found…".
27. **Liang mechanism** (l. 114–115, 374–375): "lower lexical and syntactic variety" is not in the verified finding. Check it against the paper, which attributes the bias to perplexity, and phrase it accordingly.
28. **Ethics:** GitHub learner code is personal data under GDPR/LGPD for EU and Brazilian authors. State the legal basis or ethics-board exemption, and confirm that names in comments and strings are removed from the released corpus.
29. **Prose** is clean. None of the banned words appear (delve, realm, crucial, leverage, furthermore, "it is worth noting"). Phrases such as "gave an answer we did not expect" and "a free pass rather than a penalty" are fine for C&E.
30. **Author block:** a single author with CRediT covering all roles. Confirm this is intended, and that the corresponding-author details are correct.

---

## Number check

Source key: P = results/paper_numbers.json, M = results/metrics.json, D = recomputed from data/run logs.

| # | Location | Paper value | Stored value (key) | Result |
|---|---|---|---|---|
| 1 | Abstract, Table 1 | 3,708 human units | 3,708 (n_human_audit) | PASS |
| 2 | Abstract | 903 AI units | 903 (n_ai_audit) | PASS |
| 3 | Abstract/Table 4 | STY LRN-EN 34.2% | 34.2 (G_fpr_STY_LRNEN) | PASS |
| 4 | Abstract/Table 4 | GBM LRN-EN 38.6% | 38.6 (G_fpr_GBM_LRNEN) | PASS |
| 5 | Abstract | 5.6% / 3.6% library | 5.6 / 3.6 (G_fpr_STY/GBM_EXPEN) | PASS |
| 6 | Abstract/Table 7 | comment removal up to +20.7 | +20.7 (D_cf_GBM_strip_human_d) | PASS |
| 7 | Abstract/Table 7 | auto-format up to +6.2 | +6.2 (D_cf_GBM_black_human_d) | PASS |
| 8 | Abstract/4.3 | Arabic: 4% to 89% | 4 / 89 (G_cf_STY_cmt_ar_human_repmin/max) | PASS |
| 9 | Abstract | generic flag on beginner's script correct "at most 14%" | STY 12, CHR 14, GBM 11, **PPL 15** (G_ppv10_*_LRNEN) | **FAIL** (PPL omitted) |
| 10 | Contribution 2/Table 5 | 10.77 | 10.77 [7.86, 15.78] (G_rat_GBM_lrn_vs_exp) | PASS |
| 11 | Contribution 3/Sect. 3.6 | 7,643 checks | 7,643 (sem_applied) | PASS |
| 12 | Sect. 3.6 | 36,392 rewritten programs | 36,392 (n_variants) | PASS |
| 13 | Sect. 3.2 | 1,140 sampled, 1,440 requests | 1,140 / 1,440 (n_descr, n_gen_requests) | PASS |
| 14 | Sect. 3.2 | 213 dup / 15 parse / 1 missing | 213 / 15 / 1 (D: recomputed with assemble.py logic; 1,211 kept = 903 + 308) | PASS |
| 15 | Table 1 | AI per group 158/225/238/139/143/308 | same (n_*_a) | PASS |
| 16 | Table 1/3.1 | L2 share 89% LRN-L2, 63% EXP-L2, 7% LRN-EN | 89 / 63 / 7 (l2_*_h) | PASS |
| 17 | Table 1 | median lines 10/10/15/12/13/13/13 | same (med_*_h) | PASS |
| 18 | Table 1 | clusters 35/31/12/12/14 | same (src_*) | PASS |
| 19 | Sect. 3.3 | 47 STY features | 47 (D: len(style_features)) | PASS |
| 20 | Sect. 3.3 | 537 stdlib modules | 537 (D) | PASS |
| 21 | Sect. 3.7 | black 26.10.1 | installed 26.5.1 | **FAIL** |
| 22 | Table 2 | Applicable 98/17/40/13/64/13/5/73/86 | same (app_*) | PASS |
| 23 | Table 2 | ids_pt/ids_en preserved 639/639 | 639/639 and 3/3 (sem_ids_pt, sem_ids_en) | **FAIL** (partial) |
| 24 | Table 3 | all 48 AUROC/TPR cells | all match (G/D_auc_*, *_tprmean_*) | PASS |
| 25 | Sect. 4.1 | GBM D Haiku 61%, Opus 36% | 61 / 36 (D_tpr_GBM_haiku/opus) | PASS |
| 26 | Sect. 4.1 | plain 48% vs persona 39% | 48 / 39 (D_tpr_GBM_plain/student) | PASS (but confounded by pool; see M9) |
| 27 | Table 4 | all 48 FPR cells | all match (G/D_fpr_*) | PASS |
| 28 | Sect. 4.2 | STY CI [26.5, 43.0]; GBM [31.6, 45.1] | same (_ci) | PASS |
| 29 | Sect. 4.2 | 1% threshold: GBM 23.9 vs 2.1 | 23.9 / 2.1 (G_fpr1_GBM_LRNEN/EXPEN) | PASS |
| 30 | Table 5 | all 32 ratios and CIs | all match (G/D_rat_*) | PASS |
| 31 | Sect. 4.2 | marked 23.5% vs unmarked 38.3% (GBM) | 23.5 / 38.3 (G_fpr_GBM_LEARNERL2marked/unmarked) | PASS |
| 32 | Table 6 | all 32 ORs and CIs | all match (G/D_or_*) | PASS |
| 33 | Sect. 4.2 | "no group effect reliable [in D] except CHR CS1" | D PPL learner 0.32 [0.16, 0.63] reliable | **FAIL** (claim contradicts table) |
| 34 | Sect. 4.2 | length strata: 34.5 / 45.6 vs 4.3 / 4.4 | same (G_len_GBM_LRNEN_0/21, EXPEN_0/21) | PASS |
| 35 | Sect. 4.2 | spread 28.6→8.5 (STY), 35.0→8.2 (GBM) | same (G/D_gap_STY/GBM) | PASS |
| 36 | Sect. 4.2 | D CS1 0.5–2.5% (CHR/STY/GBM) | 0.5 / 1.5 / 2.5 | PASS |
| 37 | Sect. 4.2 | NOV-BUG ≈ NOV-EN | 13.6 vs 15.2, 5.3 vs 5.6, 7.2 vs 7.8, 7.4 vs 6.4 | PASS |
| 38 | Sect. 4.3 | learner English at most 0.4 pp | max 0.4 (G_cf_CHR_l2eng_human_d) | PASS (note: CHR +0.4 [+0.2, +0.7] is itself reliable) |
| 39 | Sect. 4.3 | D GBM l2eng +0.2 [−0.2, +0.5] | same | PASS |
| 40 | Sect. 4.3 | ids_pt at most ~2 pp | max 2.1 (G_cf_PPL_ids_pt_human_d) | PASS |
| 41 | Sect. 4.3 | PPL human 3.8%→0.6–0.9% | 3.8 → 0.9 / 0.8 / 0.6 | PASS |
| 42 | Sect. 4.3 | PPL AI 6.7%→<1% | 6.7 → 0.7 / 0.7 / 0.4 | PASS |
| 43 | Sect. 4.3 | G STY Arabic +37.7 | +37.7 | PASS (CI misleading; M3) |
| 44 | Sect. 4.3 | "3 of 5 resamples" | rep_cf 87.2, 5.4, 88.5, 4.4, 87.2 (M) | PASS |
| 45 | Sect. 4.3 | D STY Arabic +5.4 | +5.4 | PASS |
| 46 | Sect. 4.3 | D CHR/GBM Portuguese −3.9 / −1.7 | same | PASS |
| 47 | Sect. 4.3 | strip D +10.4 / +9.0 / +20.7 | same | PASS |
| 48 | Sect. 4.3 | GBM 4.7%→25.4% | 4.7 / 25.4 (_b/_c) | PASS |
| 49 | Sect. 4.3 | black D +3.1 to +6.2 | 3.1 / 4.1 / 6.2 | PASS |
| 50 | Sect. 4.3 | noise GBM human −3.1; AI −16.4 GBM, −12.1 CHR | same | PASS |
| 51 | Table 7 | all 42 cells | all match (D_cf_*) | PASS |
| 52 | Sect. 4.3 | AI comment removal +13.5 GBM; black +9.5 CHR | same | PASS |
| 53 | Table 8 | 15 rows × 4 columns | all match (Gc_/Dc_ auc, tprmean, min/maxfpr, rat; loc_*) | PASS |
| 54 | Sect. 4.4 | canonicalised GBM AUROC 0.86→0.77; CHR 0.83→0.77 | same | PASS |
| 55 | Sect. 4.4 | GBM spread 8.2→13.0 | 13.0 (Dc_gap_GBM) | PASS |
| 56 | Sect. 4.4 | CHR learner ratio 1.91→5.60 | 5.60 (Gc_rat_CHR_lrn_vs_exp) | PASS |
| 57 | Sect. 4.4 | per-course FPR 4.9–6.7 (GBM), 4.7–6.7 (CHR) | same (loc_*_fprmin/max) | PASS |
| 58 | Sect. 4.4 | per-course GBM TPR 53 / 52 / 24 | 53 / 52 / 24 (loc_GBM_tpr_LRNL2/NOVEN/LRNEN) | PASS |
| 59 | Table 9 | 30 cells | all match (G/D_ppv10_*) | PASS (but PPL rows omitted) |
| 60 | Sect. 4.4 | 12 / 14 / 11 %; library 54% | same | PASS |
| 61 | Sect. 4.4 | D beginners 27–36% | 27 / 36 / 29 | PASS |
| 62 | Sect. 4.4 | 30% prevalence, D GBM 62% | 62 (D_ppv30_GBM_LRNEN) | PASS |
| 63 | Sect. 5.1 | CS1 up to 2.69× | 2.69 | PASS |
| 64 | Sect. 5.1 | learner penalty "about two-fold" in D | 2.27 / 2.08 (STY/GBM) | PASS |
| 65 | Sect. 5.1 | "Lexical and boosted [in-domain] … other languages signal human" | D GBM Arabic +1.2 [+0.8, +1.6] (opposite) | **FAIL** (over-generalisation) |
| 66 | Sect. 4.2 | "seven to eight times nominal" | 6.8× and 7.7× | PASS (approximately) |
| 67 | Sect. 3.4 | G 5 resamples, D 3 fold assignments | G_reps 5, D_reps 3 | PASS (Dc = 2, not disclosed) |
| 68 | Fig. 1 / Sect. 3.7 / l. 424 | counterfactual augmentation results | no scores_Da.npz; Da run incomplete | **FAIL** |
| 69 | Highlights | ≤ 85 characters | Highlight 2 = 90 | **FAIL** |
| 70–73 | Citations | Liang 61.22%; Idialu F1 0.91; Caliskan 1,600 / 94%; Hans >90% at 0.01% | match refs.json | PASS |

Citation checks with problems: Hoq 2024 (over-claim, M9), Chouldechova 2017 (misattribution, M9), Lau & Guo 2023 used for "assessment design over policing" (unsupported, M9), Dasgupta & Hill 2017 inference (minor 25), Liang mechanism (minor 27), Pratama "similar gap" (minor 26). The other 30 citations I checked agree with their 'finding' fields.

## Code vs. text: methodological claims checked

| Claim | Code | Verdict |
|---|---|---|
| G: 4 calibration packages, train on 10, 5 resamples, threshold = 95th/99th percentile of calibration humans | run_audit.py G branch | Matches |
| D: grouped 5-fold by cluster, TRAIN always in training, threshold from inner grouped OOF humans, 3 repetitions | run_audit.py D branch | Matches. TRAIN is a single inner group (minor 20). Dc uses 2 reps and 2 inner folds, which is not disclosed |
| Cluster bootstrap with whole repos and packages; Refactory within assignment | analyze.py `boot_groups` | Matches. The training-resample variance is not included (M3) |
| GEE: fractional logit, independence, cluster-robust, reference = library; group, marker and log length | analyze.py `smf.gee('flag ~ novice + learner + l2 + loglines')` | Matches. `script` is built but collinear with learner, so it is unused (M2) |
| Language rewrites strip, then insert phrasebook comments at seed-fixed positions, compared with cmt_en | transforms.py `comments()`; analyze.py CF map | Matches (8 template phrases) |
| Idiom rewrites compared with the AST round-trip | analyze.py `'deidiom': 'rt'` | Matches. The idiom fix timing is misreported (minor 3) |
| Per-course threshold = 95th percentile of a random half of own human code | analyze.py `local` | Matches the text, but the split is by unit, not by cluster (M8) |
| AI cluster inherits the source human cluster | assemble.py `source = src_of[...]` | Matches |
| Detector hyperparameters (C, n-grams, 60k features, 4-gram, d = 0.75, GBM 300 / 0.06 / 15) | detectors.py | Matches. min_df = 3, GBM l2 = 1.0 and the comment/string word caps (12/20) are not reported |
| Counterfactual augmentation adds every rewrite of training units | run_audit.py `AUG` | Implemented, but the run never completed (M1) |
