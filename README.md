# Replication package: "Do AI-Generated Code Detectors Penalize Novices and Programmers Writing in Languages Other Than English? A Fairness Audit"

Pipeline (code/):
1. build_corpus.py, build_extra.py, make_spec_batches.py, make_gen_batches.py, assemble.py: corpus and matched AI code
2. transforms.py, verify_semantics.py, make_variants.py: counterfactual rewrites and their test-suite check
3. detectors.py, run_audit.py {G,D,Gc,Dc,Da}, run_extra.py {G,D}: detectors, regimes and scoring
4. analyze.py, ppl_oov.py, sty_nonascii.py, paper_numbers.py, verify_claims.py: every number in the paper
5. figures.py, fig_framework.py, manuscript.py, resolve.py, build_docx.js: figures and manuscript

data/: AI-generated units, generation requests (task descriptions), an index of human units (id, pool, source),
and the source manifest (repository URLs, PyPI versions). Human-written code is third-party and is not included;
re-download it from the manifest (learner repos: files last committed on or before 2022-06-30; PyPI sdists as
listed; Refactory: github.com/githubhuyang/refactory, data.zip).
results/: stored scores (npz), metrics.json, paper_numbers.json (every quoted number), verify_claims.json (61/61).
reviews/: internal referee report on the first draft and verification report on the revision.
Software: Python 3.13.16, scikit-learn 1.9.1, NumPy 2.5.3, SciPy 1.18.1, statsmodels 0.15.0, black 26.10.1.

Added 2026-12-17: code/sensitivity_cutoff.py, data/learner_last_dates.json and results/sensitivity_cutoff.json (Section 4.5);
seven learner repositories and the TRAIN, EXP-SCR and Refactory sources added to data/sources_manifest.json.
