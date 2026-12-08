<!-- TEMPLATE. Replace every <FILL> with REAL numbers from results/full/. Delete these comment lines.
     Target 2,500–3,500 words excluding References/Appendix/AI disclosure. Do not report anything you did not run. -->
# Detecting Account-Takeover Logins with Classical ML on the RBA Dataset

## 1. Abstract
<FILL 150–250 words: question; data (Wiefling et al. 2022, N users/logins, K takeover rows); approach (LR baseline vs tree vs forest; basic vs history features; nested grouped CV); headline numbers (AP, recall, precision, FP); conclusion; limitation: very few positives and synthetic feature values.>

## 2. Introduction
Stolen credentials let attackers log in with a valid password, so the authentication succeeds and static controls (lockout, MFA prompts) don't help. Risk-based authentication scores a *successful* login by how unusual its context is. **Question:** among successful logins, can a model flag ATO logins from context (time, network, device) and does adding each user's own login history help beyond context alone? Useful evidence = better-than-baseline ranking (average precision) and a workable precision/recall at a realistic review budget, under an evaluation that does not leak users across train and test.

## 3. Background / related work
- Risk-based authentication and the dataset's source study: Wiefling et al. (2022) evaluated a Freeman et al. (2016) RBA model on this service.
- Jurišić et al. (2023): review of user-behavior analysis for compromised accounts. Doerfler et al. (2019): login challenges against takeover.
- Tutorial used for orientation: irissees/Account-Takeover-Classification (GitHub). <FILL: what you reused vs. changed — my contribution is the user-level sampling, causal history features, nested grouped CV and threshold/alert-budget analysis.>
- Why average precision rather than accuracy under extreme imbalance. <FILL 2–3 sentences>

## 4. Data
**Source/permissions.** Zenodo doi:10.5281/zenodo.6782155, v1.0.0, CC BY 4.0 (redistribution of a sample allowed with attribution). The authors state feature values are *plausible but artificial* (synthesized from real login behavior of >3.3M Norwegian SSO users); results therefore do not transfer to production systems.
**Observation.** One successful login. **Target:** `Is Account Takeover` (flagged by the service's incident response team).
**Features.** Basic: hour (sin/cos), weekday, weekend flag, round-trip time (+missing flag), country, ASN, browser name, OS name, device type. History (computed only from that user's strictly earlier successful logins): first-login flag, log prior logins, log seconds since previous login, "new" country/ASN/browser/OS/device-combination, share of earlier logins from the same country/ASN. Ablation: `Is Attack IP` (membership in a known-attacker list).
**Sampling.** Raw file has <FILL> rows; the paper reports 87 ATO logins among ~31M, so the sample keeps all ATO users and a hash-selected fraction of other users (config.py). **Counts (from results/full/cleaning_report.json):** <FILL table: rows loaded → successful only → after bad-timestamp drop → after dedup; users; takeover rows; rate>. Sample vs full: <FILL from data/sample/selection_info.json>.
**Missingness/limitations.** <FILL RTT missingness %, other>. Few positives (<FILL>) → wide uncertainty; ATO labels come from incident response and may miss undetected takeovers; synthetic feature values; successful-only scope.

## 5. Methodology
**Baseline & comparison.** Logistic Regression (class-balanced, one-hot categoricals) is the baseline; Decision Tree (interpretable) and Random Forest (ensemble) are the alternatives. Second axis: feature set basic → history → history+attack-IP.
**Validation.** Nested CV: outer 5-fold `StratifiedGroupKFold` (group = user, stratified on label) gives untouched test folds (<FILL> repeats in full); inner 3-fold grouped CV on the outer-train part chooses hyperparameters (grid in config.py, scoring = average precision) and, from out-of-fold predictions, the decision threshold maximizing F1. Test folds are scored once.
**Leakage safeguards.** All imputation, scaling and encoding sit inside the sklearn Pipeline and are fit on training data only; grouping by user stops one user's logins appearing in both train and test; history features use only earlier logins of the same user; `Is Attack IP` is isolated as an ablation because it is close to label-adjacent. Caveat: folds are not time-ordered; see Limitations.
**Metrics.** Average precision (threshold-free, primary), ROC-AUC, recall at a 1% alert budget, and pooled precision/recall/F1/false-alarm rate (confusion counts summed over test folds). Accuracy is reported but not used for selection since predicting "normal" always scores ≈ <FILL>%.
**Config/seeds:** config.py, SEED=42; `results/full/run_config.json`.

## 6. Results
Higher is better except false-alarm rate. Dataset: **full subset**; nested CV as above. Source: [results/full/metrics_summary.csv](results/full/metrics_summary.csv).

<FILL: paste results/full/metrics_summary.md here>

![Average precision by model and feature set, mean ± SD over outer folds](results/full/model_comparison.png)
![Pooled out-of-fold precision-recall curves, history features](results/full/pr_curves_history.png)
![Impurity importances for tree and forest, history features (descriptive)](results/full/feature_importance.png)

**Narrative to write from the table:** baseline vs alternatives; effect of history features; effect of attack-IP flag; spread across folds; what changed between attempts, including anything that did not help (e.g., <FILL>). Sample-run results (results/sample/) only demonstrate the pipeline works.

## 7. Discussion
<FILL: answer the question with numbers. Error analysis from `results/full/errors_false_negatives_*.csv` and `errors_false_positives_*.csv` (what do missed takeovers look like — same country/ASN as the user's history? what triggers false alarms — new device for a legitimate user?). Tradeoffs: threshold vs analyst workload (recall@1%). Limits: ~<FILL> positives so CIs are wide, differences smaller than the fold SD are not established; synthetic features; random-by-user folds rather than chronological; importance plots are not causal; no claim about production. Next steps.>

## 8. Conclusion
<FILL one short paragraph, no new results.>

## 9. References
- Wiefling, S., Jørgensen, P. R., Thunem, S., & Lo Iacono, L. (2022). *Pump Up Password Security! Evaluating and Enhancing Risk-Based Authentication on a Real-World Large-Scale Online Service.* ACM TOPS 26(1), 6. https://doi.org/10.1145/3546069
- Wiefling, S., et al. (2022). *Login Data Set for Risk-Based Authentication* (v1.0.0). Zenodo. https://doi.org/10.5281/zenodo.6782155
- Jurišić, M., Tomičić, I., & Grd, P. (2023). User Behavior Analysis for Detecting Compromised User Accounts: A Review Paper.
- Doerfler, P., et al. (2019). Evaluating Login Challenges as a Defense Against Account Takeover. <FILL venue/DOI>
- Freeman, D. M., et al. (2016). Who Are You? A Statistical Approach to Measuring User Authenticity. NDSS. <verify>
- Pedregosa, F., et al. (2011). Scikit-learn: Machine Learning in Python. JMLR 12.
- https://github.com/irissees/Account-Takeover-Classification

## 10. Contributions and AI Assistance
Individual project by Josh Philip. AI tool: Claude (Anthropic) assisted with drafting the repository structure, pipeline code, README and report template. <FILL honestly: what you changed/wrote yourself.> Checks: I read and can explain every module, ran a fresh-clone sample run, <FILL e.g. verified no leakage by …>, and all numbers in this report come from my own runs in `results/`. The tests/ smoke test uses synthetic data for code checking only.
