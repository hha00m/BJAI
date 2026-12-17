# Independent verification of the revised manuscript (AI-code detector fairness audit, C&E)

Inputs checked: build/manuscript.txt and PDF pages 5, 12, 14 and 17 (Figs 1, 2, 3 and 5), results/paper_numbers.json, results/metrics.json, analyze.py, run_extra.py, build_extra.py, detectors.py, refs/refs.json, run logs. Line numbers below are the manuscript's own numbers (l. N).

## 1. Status of the earlier MAJOR issues

| # | Status | Evidence |
|---|---|---|
| M1 Augmentation (Da) missing | **RESOLVED** | run_Da.log ends with "done Da" (2 reps). Table 8 has the "In-domain, augmented" rows, and all 12 cells match `Da_*`. Results are in Sect. 4.4 l. 450–455. The mitigation count is consistent: Fig. 1 caption and l. 302 both say four. Reps are disclosed at l. 310. |
| M2 Novice penalty = script effect | **RESOLVED (residual caveats)** | EXP-SCR control added (190 scripts, 5 packages): Table 1, Table 4, Table 5 "Learner/scripts", and a GEE `script` term (Table 6). Abstract, highlights and 5.1 are reframed as "form of coursework". Not done: fix (c), generic TPR next to FPR for learner scripts. New caveats are listed in E1 below (5 clusters, GBM ratio CI includes 1, refitted models). |
| M3 CIs leave out training-run variance | **RESOLVED** | analyze.py `stats`/`repdraw` draws one run per iteration and resamples clusters, and the counterfactuals use the same scheme by cluster (l. 256–260, Alg. 1). STY Arabic is now +37.7 [−22.2, +76.9]. G still has 5 runs, so the suggested ≥10 was not done. |
| M4 "Non-native" construct | **PARTLY** | The abstract and body now say "learners writing in other languages", and Limitations l. 523–527 disclose the gap. The title and the keyword "Non-native English speakers" are unchanged. The abstract still says "learner-style English had no measurable effect" on the strength of the l2eng probe (17% of units, synthetic errors). The task/curriculum confound for LRN-L2 is not discussed. |
| M5 Weak detectors / PPL vocabulary artefact | **PARTLY (honestly disclosed)** | No pretrained detector, which cannot be done here. OOV rates added (l. 405–406; `oov_*` match). PPL claims are restricted (l. 494–495 "our likelihood detector … did not know the words"). Limitations at l. 536–539. |
| M6 "at most 14%" contradicted | **RESOLVED, but a new error was introduced** | Table 9 now includes PPL, and l. 473 "11%–15%" matches. The new abstract claim "at most 36%" is false for other-language beginners (E2). |
| M7 Statement contradicts Table 6 | **RESOLVED** | The false sentence was removed. The l. 380–381 claims (CS1 term not reliable; L2 marker lowers odds for CHR, PPL and GBM) match `G_or_*`. |
| M8 Per-course calibration leaks / naming | **RESOLVED (minor residual)** | analyze.py now splits whole clusters (`cal_c`). Renamed "per-population". The CS1 caveat is at l. 462–464 and the archive caveat at l. 309. `fpr_sd` is computed but not reported (threshold uncertainty). See E7 for "two or three". |
| M9 Citation misuse | **PARTLY** | Hoq (l. 132–134, 209) and Chouldechova (l. 149–150) are now correct, and Lau & Guo was removed from 5.2. Still open: the persona effect (l. 329–330) is pooled, confounded and has no CIs. Intro l. 37–39 still cites Lau & Guo / Prather for "redesigned assessment … many considered detection" (E13). |
| M10 Scope for C&E | **PARTLY** | Per-learner term risk added (Sect. 3.5 l. 269–271, Table 9, l. 475–479). 5.2 has four implications. There is no tie to the integrity-policy literature, and still no learners or instructors (disclosed at l. 543–545). |

## 2. Number check

**About 470 values checked; all but the items listed in Section 4 pass.** Every table cell was compared with paper_numbers.json:

- Table 1: n, AI n, clusters, L2 %, median lines. 56 values; all pass, including EXP-SCR 190 / 5 / 6 / 54 and TRAIN 713 / 308 / 2 / 13.
- Table 2: 20 values; all pass, including ids_pt/ids_en 639/639 and 3/3.
- Table 3: 56 values; all pass.
- Table 4: 56 values; all pass, including EXP-SCR 92.4 / 18.1 / 0.1 / 69.7 / 10.4 / 2.0 / 0.0 / 13.6.
- Table 5: 36 ratios with CIs; all pass. The PPL "–" cells are discussed in E9.
- Table 6: 36 ORs with CIs; all pass. The generic PPL n/a cells are discussed in E8.
- Table 7: 42 values; all pass.
- Table 8: 60 values; all pass, including Da rows (STY 0.77 / 16 / 0.6–5.4 / 2.16; CHR 0.82 / 41 / 0.2–11.4 / 0.66; GBM 0.84 / 40 / 3.4–9.5 / 1.49) and per-population rows (`loc_*`).
- Table 9: 56 values; all pass, including the term columns `*_risk_*_k10`. Caption n = 32 / 30 matches `riskn`.

Text numbers checked (about 95), all PASS unless listed in Section 4:

- Abstract and highlights: 3,708; 190; 903; 3,898; 34.2 / 38.6; 92.4 / 69.7; +20.7; +6.2; 35–48 (see E10); 38.6.
- Sect. 3: 1,140 / 1,440 / 213 / 15 / 1; 89 / 63 / 7; 7,643; 73 of 218; 36,392; Dc / Da 2 runs, Gc 5; extra_maxdev 0.35; package versions (black 26.10.1 is now the installed version).
- 4.1: 0.54–0.64; 0.77 / 0.83 / 0.86; 44%; 61 / 36; 48 / 39.
- 4.2: [22.1, 55.3]; [18.0, 59.0]; ×6.8 / 7.7; 23.9 vs 2.1; 0.37 [0.23, 0.58]; 43.6 vs 67.9; [0.51, 4.47] and [0.13, 3.65]; 9.8; 0.13–0.70; 0.61 [0.44, 0.89]; 0.37 [0.18, 0.68]; 0.47 [0.21, 0.97]; 0.18; 3.51; 49.40 / 48.12; 0.26 [0.15, 0.46]; 28.6→8.5; 35.0→8.2; 0.5–2.5; 7.7 / 10.6; 2.08 [1.03, 4.25]; 13.6; 3.81 [1.78, 13.87]; 10.7.
- 4.3: ≤0.4 pp; +0.2 [−0.5, +0.8]; ~2 pp; 3.8→0.6–0.9; 6.7→<1; OOV 7.3 / 12.8 / 19.5 / 31.0; +37.7 [−22.2, +76.9]; 3 of 5 runs (rep_cf 87 / 5 / 89 / 4 / 87; the sign reverses against rep_base 13–26, so contribution 3's "reversed sign" is verified); 4–89%; +5.4; −3.9; +1.2 [+0.1, +2.1]; +10.4 / +9.0 / +20.7; 4.7→25.4; +3.1 to +6.2; −3.1; −16.4; −12.1; +13.5; +9.5.
- 4.4: 0.86→0.77; 0.83→0.77; 8.2→13.0; 1.91→5.60; +20.7→+9.5; +10.4→+6.1; +0.2; 8.5→4.8; 8.2→6.2; CHR 10.1→11.2 (not narrowed, which is correct); 0.86→0.84; 44→40; 5.7–6.1; 12.8; 53 / 53 / 24; 11–15%; 18–36%; 84%; 35–48%; 31%.
- Statements of the "no detector / in no setting / never" type: L2-learner ratio < 1 in all of G, D, Gc, Dc and Da (max 0.79, Dc GBM), so this PASSES. "No detector penalised CS1 novices" in-domain: all D novice ratios and ORs are < 1, so this PASSES. "Three of four detectors flagged experts' scripts more" (generic) holds for point estimates, but see E1.
- Highlights are 84 / 80 / 83 / 84 / 83 characters, all ≤ 85 (PASS). Highlight 5's content is wrong (E3).

## 3. Citation check against refs.json

PASS: Liang (61.22%, seven detectors), Hans, Mitchell, Gehrmann, Sadasivan, Weber-Wulff, Elkhatat, Perkins, Caliskan, Idialu, Oedingen, Nguyen, Hindle, Xu & Sheng, Shi, Ye, Hoq (now correct), Orenstrakh, Pan, Suh, Prather 2023 (71 / 20 / 22), Prather 2024, Kazemitabaar, Becker 2023, Denny, Guo, Becker 2019, Baker & Hawn, Hardt, Chouldechova (now correct), Kusner, Garg, Hu.

Over-claims that remain:
- **Pratama (l. 50)**: "reported a similar gap". The source is one tool on 72 abstracts (25% vs 11% over-detection). Fix: "a smaller single-tool study found higher AI scores for non-native authors of abstracts".
- **Dasgupta & Hill (l. 142–144)**: "which suggests that many write code that mixes their own language with English keywords" does not follow from a Scratch repertoire finding, and the verified source is a blog summary. Fix: delete the inference.
- **Liang mechanism (l. 118–120, 399–400)**: "lower lexical and syntactic variety … raises a language model's confidence" is not in the verified finding. Verify against the paper (perplexity) or rephrase as "lower perplexity of less varied prose".
- **Lau & Guo / Prather 2023 (l. 37–39)**: "Some redesigned assessment … and many considered detection". The finding says only that there was a ban/integrate split and that short-term anti-cheating measures were common. Fix: "…others banned the tools, and short-term anti-cheating measures were common".

## 4. Remaining errors and unsupported claims (exact list)

| ID | Location | Text says | Stored value | Suggested fix |
|---|---|---|---|---|
| E1 | Abstract l. 20; Highlight 3; l. 343–345; 5.1 l. 485 | Expert scripts "flagged even more often (92.4% and 69.7%)"; "three of the four detectors flagged experts' scripts more" | `G_fpr_GBM_EXPSCR_ci` [16.0, 100.0]; per-run 68 / 97 / 57 / 100 / 27%. `G_rat_GBM_lrn_vs_scr` 0.55 [0.40, 1.27] and CHR 0.69 [0.31, 3.03] both include 1; only STY 0.37 [0.23, 0.58] is reliable (GEE learner term: STY and GBM reliable, CHR not). Generic EXP-SCR scores come from **re-fitted** models that deviate up to 0.35 log-odds (`extra_maxdev_G`) from the models that set the stored thresholds. Only 5 package clusters. | Report the GBM CI and run range in 4.2. Say that the unadjusted learner/script difference is reliable only for STY (and STY/GBM after adjustment). Recompute generic thresholds with the refitted models, or report flag agreement between refitted and stored scores on audit units. Add "5 packages" as a limitation. Soften 5.1's "three of the four". |
| E2 | Abstract l. 26–28 | "a flag on a beginner's script was correct in at most 36% of cases" (in-domain) | `D_ppv10_CHR_LRNL2` 52, `D_ppv10_GBM_LRNL2` 51, `D_ppv10_STY_LRNL2` 36 | "…a flag on an English-writing beginner's script was correct in at most 36% of cases (52% for other-language learners)". |
| E3 | Highlight 5 | "Generic detectors would flag most honest learners at least once in ten submissions." | `G_risk_*_k10`: LRN-EN STY 78, CHR 51, PPL 25, GBM 84; LRN-L2 72, 43, 6, 74 | "Two generic detectors would flag over 70% of honest learners within ten scripts." (79 chars) |
| E4 | Contribution 2, l. 81–82 | "Generic detectors flagged beginners' scripts several times as often as library code" | lrn_vs_exp G: STY 6.08, GBM 10.77, CHR 1.91, PPL 0.36 | "Generic stylometric and boosted detectors flagged…". |
| E5 | 5.1 l. 484–485, 488–489 | Scripts "flagged at several times the nominal rate whether a beginner or an expert wrote them"; "A tool calibrated on general code will accuse students at several times its advertised rate, whoever they are" | G LRN-EN: CHR 12.5 (2.5×), PPL 3.6 (below nominal); G EXP-SCR PPL 0.1, CHR 18.1 | Restrict to STY and GBM, or write "up to seven times". |
| E6 | 4.4 l. 446–448 | Canonicalisation lowered AUROC "without narrowing the spread of false-flag rates" | `Dc_gap_STY` 5.8 vs `D_gap_STY` 8.5; `Dc_gap_CHR` 9.4 vs 10.1 (narrowed); GBM 8.2→13.0 (widened) | "…narrowed the spread only for STY (8.5→5.8, at a cost of TPR 22→12) and widened it for GBM (8.2→13.0)". |
| E7 | 4.4 l. 463 | "a threshold calibrated on two or three assignments" | analyze.py always calibrates on `len(cls)//2` = 2 of 5 assignments | "calibrated on two assignments … (12.8% on the other three)". |
| E8 | Table 6, generic PPL, Learner and Script | "n/a … terms are not identified" | `G_or_PPL_learner` 13.80 [2.42, 78.67]; `G_or_PPL_script` 0.03 [0.01, 0.16] (finite, because the generic PPL EXP-SCR rate is 0.1%, not 0). n/a is correct only in-domain (0.0%, OR ≈ 1e10). | Report the generic values with a quasi-separation note, or change the caption to "estimates unstable (one expert script flagged)". Note that for PPL learners are flagged more than expert scripts. |
| E9 | Table 5 caption | "– = … ratio is undefined" | `G_rat_PPL_lrn_vs_scr` 33.83 [5.51, 7.5e7] (defined but unstable); D is undefined (0/0) | "…undefined (in-domain) or unstable (generic)". |
| E10 | Abstract l. 25–26 | "35–48% of honest English-writing learners" (in-domain) | STY 40, CHR 35, GBM 48, **PPL 24** | Add "with the three trained detectors" (the Conclusion already says this). |
| E11 | 4.4 l. 452–453 | Augmentation "removed the comment-language effects" | `Da_cf_STY_cmt_ar_human` +1.5 [+1.0, +2.1], `cmt_zh` +0.9 [+0.5, +1.3] (still reliable); PPL unchanged (−2.7 to −2.9) because it is not trained | "largely removed them for the trained detectors (STY Arabic +5.4→+1.5; CHR Portuguese −3.9→+0.2)". |
| E12 | 4.3 l. 410–412 | "The feature responsible, the share of non-ASCII characters, is almost constant in the English training code, so its weight is fixed by a handful of examples" | No stored coefficient or feature analysis supports this | Add the per-run coefficient of the non-ASCII feature, or hedge ("most likely"). |
| E13 | Intro l. 37–39 | Lau & Guo / Prather 2023 for "redesigned assessment … many considered detection" | refs.json: ban/integrate split, short-term anti-cheating measures | Soften (see Section 3). |
| E14 | Fig. 1 (p. 5) | Boxes say "per-course threshold calibration" and "cluster-bootstrap CIs"; no EXP-SCR population; no term-risk measure | Text now says per-population, two-level bootstrap, EXP-SCR | Redraw Fig. 1. |
| E15 | 4.1 l. 328–330 | Persona 48% vs 39% | Pooled; "plain" includes all library AI code; no CIs | Report within-pool values with CIs, or note the confound. |
| E16 | l. 84 | "thirteen behaviour-preserving rewrites" | 11 rewrites + 2 controls (cmt_en, rt) | "eleven rewrites and two controls". |
| E17 | Data availability l. 571 | "[REPOSITORY URL / DOI TO BE ADDED]" | — | Add DOI. |
| E18 | 4.3 l. 424–425; 5.2 l. 511–512 | Style-guide / auto-formatter policy inference | Generic black: STY +0.5 [−0.9, +2.3], GBM +0.8 [−0.3, +1.9] (n.s.), CHR +1.3 | Qualify by regime and phrase it as a hypothesis (old minor 15). |
| E19 | Reproducibility (analyze.py `boot_sets`) | "Every number … computed by a script" | Bootstrap seeds come from `hash(name)`, which Python randomises per process; PYTHONHASHSEED is not set anywhere, so CIs change slightly between runs | Seed with `zlib.crc32(name.encode())`, or set PYTHONHASHSEED. |
| E20 | 3.4 l. 248 | Expert scripts "scored by the same models" | In regime D, each script's flag is the mean over the 5 outer-fold models (run_extra.py) | Say so in one clause. |

Old minor issues still open: multiplicity (17), GDPR / licence (28), the "small" idiom effects vs the black effect (14), and NOV-EN student dependence (19, now partly addressed by "no student identifiers"). Please also confirm the author block: the sole author is listed as Hayder Hasan Oudah Al-Ghanimi, Dept. of Engineering Artificial Intelligence Techniques (old minor 30).

## 5. Verdict

The revision fixes the substantive problems. The Da run is complete, the expert-script control and `script` term are in place, the bootstrap is two-level and clustered, the calibration split is by cluster, and Table 9 is complete with per-learner risk. Every table cell matches the stored results. What remains is mostly scope wording (E2–E6, E10, E11) and one substantive robustness caveat on the new headline control (E1). These should be fixed before submission.
