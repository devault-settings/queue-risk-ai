# Post-hoc test scores

After the signed-off test run of Nov 24 (reports/final_run_log.md). These do NOT change the reported results or the headline model.

## 2026-11-24 21:59 | commit b47606e | environment: GPU (Colab) | run: notebooks/tabpfn_posthoc_test_ran.ipynb

- LASSO logistic: test AUC 0.566 [0.516, 0.621] | out-of-time 2015-18 0.669 | top 20% built 5.8% (1.57x average)
- Gradient boosting: test AUC 0.531 [0.473, 0.587] | out-of-time 2015-18 0.641 | top 20% built 5.2% (1.40x average)
- TabPFN (pre-trained transformer): test AUC 0.530 [0.471, 0.589] | out-of-time 2015-18 0.645 | top 20% built 4.7% (1.27x average)

**Correction (added Nov 24, on the laptop):** the "LASSO logistic" line above is NOT a LASSO. Colab's scikit-learn is older than 1.8, where `l1_ratio=1.0` is ignored unless `penalty="elasticnet"`, so it fit an L2 (ridge) model. Refitting L2 at C = 0.1 on the laptop reproduces it exactly (out-of-time 0.669, test 0.566). The real LASSO (signed-off run, laptop, scikit-learn 1.9.1) scores **0.613** on test and 0.686 out of time. Fixed in `models.L1_PENALTY`; the selftest now checks that the LASSO really is L1. TabPFN and gradient boosting are unaffected.

## 2026-11-25 23:38 | commit 4f9b23e | run: python -m queue_risk.calibrate --posthoc-test

Recalibration (shift of the frozen LASSO's log-odds to a build rate known at entry), scored on the 2019-2020 test cohort AFTER the signed-off run. Does not change the reported results.

- 2019: actual build rate 4.6%, raw mean prediction 9.1%; targets: latest-closed 20.0%, early-signal 2.0%. Top 25 by chance x MW: actual 3.3% of MW built; predicted raw 6.9%, latest-closed 15.5%, early-signal 1.5%
- 2020: actual build rate 3.0%, raw mean prediction 7.9%; targets: latest-closed 14.5%, early-signal 3.3%. Top 25 by chance x MW: actual 2.0% of MW built; predicted raw 11.2%, latest-closed 19.5%, early-signal 4.9%
- Decision vs. the 28% break-even: raw: says back early in []; right in 2 of 2 years; latest-closed: says back early in []; right in 2 of 2 years; early-signal: says back early in []; right in 2 of 2 years
