<!-- TEMPLATE. Replace every <FILL> with REAL numbers from results/full/. Delete these comment lines.
     Target 2,500–3,500 words excluding References/Appendix/AI disclosure. Do not report anything you did not run. -->
# Detecting Account-Takeover Logins with Classical ML on the RBA Dataset

## 1. Abstract
Account takeover is difficult to detect using static controls because the takeover already occurred due to the attacker successfully logging in. The question I am seeking the answer for is whether machine learning algorithms like Random Forest, Decision Tree and Logistic Regression can correctly identify account takeover among successful logins. I will also incorporate users' with login history and determine if that makes a difference as well. The dataset I am using is a synthetic Risk-Based Authentication dataset (Wiefling et al., 2022). This dataset is a user-sampled subset of 131,066 successful logins from 32,939 users, containing 140 account takeover rows (comprising of 0.107%). I compare the baseline logistic regression, decision tree and random forest first with single login features, then adding user login history features, then incorporating an attacker IP flag on top of the history. Evaluation uses nested 5-fold cross-validation based on the user with preprocessing and thresholds fit on training data. The random forest with history features performed the best (average precision 0.537 ± 0.075 vs 0.383 for logistic regression and 0.366 for decision tree; pooled precision of 0.566, recall 0.521, 56 false positives, 67 false negatives). The average precision was boosted because of the history features (random forest 0.237 to 0.537), while attacker flag did not contribute much. Error analysis shows false positives and false negatives both look like logins from different countries/networks, which alludes to the model being unable to separate account takeovers from legitimate use due to location changes. With only 140 positive account takeovers, synthetic data and non-chronological folds, this is only suggestive results and cannot be used to mirror production systems, only pertain to this dataset.

## 2. Introduction
Unauthorized access to enterprise networks and software could lead to account takeover, which is a significant violation of confidentiality, integrity and availability. Technical controls like account lockout policies and multifactor authentication can mitigate account takeover, however, they do not provide an efficient way for monitoring behavior and determining whether that user behavior is suspicious. In this project, machine learning will be utilized to analyze potentially malicious login patterns to supplement traditional authentication-based technical controls

## 3. Background / related work
- Risk-based authentication and the dataset's source study: Wiefling et al. (2022) evaluated a Freeman et al. (2016) RBA model on this service.
- Jurišić et al. (2023): review of user-behavior analysis for compromised accounts. Doerfler et al. (2019): login challenges against takeover.
- Tutorial used for orientation: irissees/Account-Takeover-Classification (GitHub). My implementation differed from this tutorial as I performed most data preprocessing within the pipeline to avoid leakage. I also performed threshold selection within inner folds, meaning I split the training and testing datasets into inner and outer training and testing, where the outer folds are held out until the very end and cross validation occurs in the inner training and testing datasets. This again, prevents leakage that can result in incorrect reporting of accuracy and F1 scores. This also tests the entire pipeline in such a way that the threshold selection and model tuning within the inner folds ideally mirrors the same process performed on new data.
- Why average precision rather than accuracy under extreme imbalance: Average precision (AP) is a much better metric compared to accuracy under extreme class imbalance. AP finds and prioritizes the rare positive class in a heavily skewed dataset dominated by negative classes. On the other hand, accuracy counts the true negatives heavily, which makes the majority class look better than the minority class, even though the dataset is heavily skewed one way. Intrusion detection is very skewed unfortunately due to false positives. Network activity constantly happens within organizations that when a developer does a routine procedure, it could occasionally be marked as malicious. AP allows for those false positives to be calculated into the metric despite affecting the accuracy and normal precision negatively.

## 4. Data
**Source and permissions**: I used the *Login Data Set for Risk-Based Authentication* (Wiefling et al., 2022; Zenodo, doi:10.5281/zenodo.6782155, v1.0.0), released under CC BY 4.0, which allows redistributing a sample with attribution. The data was collected from real login behavior of around 3.3 million users of a Norwegian single sign-on service, and the authors state that the feature values are plausible but artificial. The results describe the dataset rather than the production systems.

**Observation and target**: One observation is one *successful* login. The target is `Is Account Takeover`, set when the service's incident response team identified the login as an account takeover. I reduced the scope of the question to successfully authenticated logins to ask whether those can be under suspicion.

**Features**: basic features come from single login: hour of day, weekday, weekend flag, round-trip time (including missing-value flag), country, ASN, browser name, OS name, and device type. History features use only the same user's strictly earlier successful logins: first-login flag, log number of prior logins, log seconds since the previous login, whether the country, ASN, browser, OS or device combination is new for that user, as well as the collection of earlier logins from the same country and ASN. I tested `Is Attack IP` (membership in a known-attacker list) separately.

**Sample sizes**: the raw file has 31,269,264 rows. Takeovers are extremely rare, so I sampled whole *users* (keeping their historical logins intact) using a deterministic hash of their userID, and always kept every user with a takeover login (138 users, 140 takeover rows). Only successful logins were kept.

## 5. Methodology
**Baseline & comparison.** Logistic Regression (class-balanced, one-hot categoricals) is the baseline; Decision Tree (interpretable) and Random Forest (ensemble) are the alternatives. Second axis: feature set basic → history → history+attack-IP.
**Validation.** Nested CV: outer 5-fold `StratifiedGroupKFold` (group = user, stratified on label) gives untouched test folds (<FILL> repeats in full); inner 3-fold grouped CV on the outer-train part chooses hyperparameters (grid in config.py, scoring = average precision) and, from out-of-fold predictions, the decision threshold maximizing F1. Test folds are scored once.
**Leakage safeguards.** All imputation, scaling and encoding sit inside the sklearn Pipeline and are fit on training data only; grouping by user stops one user's logins appearing in both train and test; history features use only earlier logins of the same user; `Is Attack IP` is isolated as an ablation because it is close to label-adjacent. Caveat: folds are not time-ordered; see Limitations.
**Metrics.** Average precision (threshold-free, primary), ROC-AUC, recall at a 1% alert budget, and pooled precision/recall/F1/false-alarm rate (confusion counts summed over test folds). Accuracy is reported but not used for selection since predicting "normal" always scores ≈ <FILL>%.
**Config/seeds:** config.py, SEED=42; `results/full/run_config.json`.

## 6. Results
Dataset: **full subset**; nested CV as above. Source: [results/full/metrics_summary.csv](results/full/metrics_summary.csv)
and [`results/full/fold_metrics.csv`](results/full/fold_metrics.csv).

The results below are from the **full subset**, which consists of 131,066 successful logins, 32,939 users and 140 takeover rows. These were evaluated using a nested 5-fold cross-validation with [1] repeat (see `results/full/run_config.json`). To ensure the runtime is feasible, I used a reduced configuration: 1% of users, 100 trees per forest, 1 CV repeat. AP, ROC-AUC and recall@1% are means over 5 outer test folds; precision, recall, F1, FP and FN are computed from confusion matrices pooled over those 5 folds. Higher is better for all metrics except FP and FN

### Results Summary

| Model  | Features            | AP (Mean ± SD) | ROC-AUC | Recall @ 1% | Precision | Recall | F1    | FP  | FN  |
|:-------|:--------------------|:---------------|--------:|------------:|----------:|-------:|------:|----:|----:|
| LogReg | Basic               | 0.177 ± 0.084  | 0.973   | 0.764       | 0.192     | 0.514  | 0.280 | 303 | 68  |
| Tree   | Basic               | 0.090 ± 0.031  | 0.815   | 0.521       | 0.166     | 0.243  | 0.197 | 171 | 106 |
| Forest | Basic               | 0.237 ± 0.062  | 0.921   | 0.700       | 0.207     | 0.386  | 0.269 | 207 | 86  |
| LogReg | History             | 0.383 ± 0.102  | 0.972   | 0.857       | 0.411     | 0.414  | 0.413 | 83  | 82  |
| Tree   | History             | 0.366 ± 0.073  | 0.788   | 0.593       | 0.632     | 0.343  | 0.444 | 28  | 92  |
| Forest | History             | 0.537 ± 0.075  | 0.954   | 0.807       | 0.566     | 0.521  | 0.543 | 56  | 67  |
| LogReg | History + Attack IP | 0.383 ± 0.127  | 0.974   | 0.857       | 0.467     | 0.407  | 0.435 | 65  | 83  |
| Tree   | History + Attack IP | 0.370 ± 0.082  | 0.785   | 0.586       | 0.676     | 0.357  | 0.467 | 24  | 90  |
| Forest | History + Attack IP | 0.537 ± 0.065  | 0.958   | 0.807       | 0.606     | 0.471  | 0.530 | 43  | 74  |

**Baseline vs Alternatives**: With the basic features (involving single-login), the random forests had the highest AP (0.237 ± 0.062), ahead of logistic regression (0.177 ± 0.084) and decision tree (0.090 ± 0.031). With the history features, the forest once again had the highest AP (0.547 ± 0.075), while logistic regression (0.383 ± 0.102) and decision tree (0.366 ± 0.073) were basically tied. The random forests have an advantage over the baseline by around 0.15 AP. However, due to only having 140 positives (28 per 5 test folds), this is not fully established.

**History Features (the largest change)**: When incorporating per-user historical login data, the AP increased from 0.177 to 0.383 for logistic regression, 0.090 to 0.366 for decision tree and 0.237 to 0.537 for random forest. Each gain went past their respective fold standard deviation. The pooled forest FN fell from 86 to 67 and FP from 207 to 56.

**Unsuccessful change (the attack-IP flag)**: I incorporated the `Is Attack IP` flag in order to determine whether a known-attacker list improves detection. Unfortunate it was not fruitful in the sense of significantly changing AP (random forest 0.5366 vs 0.5366; logistic regression 0.383 vs 0.383; decision tree 0.366 vs 0.370). The precision/recall balance has been slightly lopsided as random forest FP fell from 56 to 43 while recall fell from 0.521 to 0.471. This difference, however, is inconclusive given the smaller sample size.

**Takeaway: different metrics favor different models**: Random forest is best on AP and F1, Decision Tree has highest precision (0.676 with history+attackip, 24 false positives) but low recall (0.357), so it misses about 2/3 of takeovers. Logistic regression has the best ROC-AUC (Area under the curve) (0.972-0.974) and recall@1% (0.857), which means it surpasses most takeovers within the top 1% of logins even though its precision given the threshold is lower. The accuracy was uninformative (consistently scoring 0.999 over each fold)
![Average precision by model and feature set, mean ± SD over outer folds](results/full/model_comparison.png)
![Pooled out-of-fold precision-recall curves, history features](results/full/pr_curves_history.png)
![Impurity importances for tree and forest, history features (descriptive)](results/full/feature_importance.png)

## 7. Discussion
**Does this answer the question?**: Yes, but not completely. Using single-login data alone, the best model reached an AP of 0.237, about 220 times the base rate of 0.0011, but the precision and recall were around 0.2-0.4, which is not a good metric on its own. Now incorporating the user's login history, the random forest AP increased to 0.537 and the pooled precision/recall went up to 0.566/0.521, which translates to 73 true positives and 56 false positives, with 67 missed takeovers among 131,066 logins). The model raised about 129 alerts over the course of the 5 test folds, with a little over half being real takeovers. The history of the logins mattered more in the long run compared to the machine learning models. Decision Tree and Logistic Regression tied on AP once history features were present.

**Why the historical login data helped?**: The feature importance plots (Figure 3) display that the models rely on location features: `asn`, `frac_prior_same_country`, `country`, and "new ASN/country" flags, with time-of-day features providing very little contribution. A takeover in historical login is essentially "a login request is coming from a location the user is not from/has not been", which is difficult for a single login to showcase. Because of this bias, these features are merely an indication as the historical feature importance values are descriptive. The author of the dataset randomly assigned IPs and ASNs per country, therefore the ASN signal may be stronger in this dataset as opposed to actual network traffic.

### Error Analysis – Forest (History Features)

| Feature            | False Negatives (50) | False Positives (50) |
|:-------------------|---------------------:|---------------------:|
| New Country        | 0.88                 | 1.00                 |
| New ASN            | 0.94                 | 1.00                 |
| New Device Combo   | 0.58                 | 0.50                 |
| First Login        | 0.40                 | 0.22                 |
| Attack IP          | 0.40                 | 0.30                 |

This table was collated using 50 of the highest-scoring false positives (false alarms) and 50 of the highest-scoring missed takeovers (false negatives) of the random forest with history features (`results/full/errors_*_forest_history.csv`). These are near-misses, not all errors. Both columns are similar: 88% of the missed takeovers were from a new country while 94% from a new ASN as opposed to the 100%s from the false positives. The desktop Mac OS X Chrome logins and countries like Romania, Indonesia, and Canada dominated these false negatives and positives. This means this model flags "New Countries" and "New ASNs" but is incapable of telling account takeovers from legitimate users who travel or switch browsers/networks/devices. The second source of misses is completely structural. 40% of the false negatives were due to the user's first login in the data, where there is no history to compare against. I was unable to measure how common "new country" logins are among all normal logins, so I cannot say for certain how much of the false positive this explains.

**What are the tradeoffs?**: The decision tree gave the fewest false positives (24 with history+attackip) but missed about 64% of takeovers. Logisitic Regression worked with the takeovers pretty well overall (ROC-AUC was 0.97, recall@1% was 0.86) but its top-ranked alerts were often wrong (Figure 2). The random forest offered the best balance. As for which machine learning model is preferable for intrusion detection depends on the number of SOC and Cybersecurity analysts in the department and how expensive a missed takeover is compared with a legitimate user invoking a false alarm, which this project was not able to measure accurately. The thresholds were selected primarily to maximize inner out-of-fold predictions, specifically the F1 metric, and this could significantly shift precision favorable versus recall. Adding the known-attacker flag was not helpful. This could be due to location features already capturing the same type of data, making this flag attract noise.

**What these results do not confirm**: (1) With 140 takeover rows (around 28 per 5 test folds) and one CV repeat, differences smaller than the fold standard deviation (in the case of decision tree versus logistic regression) are not established. (2) Folds are grouped by user but not ordered in time, which could affect the models significantly as they use later user behavior to score earlier logins. (3) Feature values are synthetic, so results explain the dataset, not production systems. (4) 93% of round-trip times are missing, making that feature insignificant. (5) The full subset is a user-sampled version of the raw data reduced in sample size.

**Lessons and Improvements for Future**: the main lesson I was able to take away with is accuracy is meaningless when the dataset for something like intrusion detection is heavily skewed. I also understood that the way data was represented (in the instance of history login for users) mattered much more than the machine learning algorithm. In the future, I would approach this with a train/test split that also sorts the data chronologically, handle first-time logins separately and consider features like distance between countries to measure the genuine frequency of legitimate users appearing to be from "new country".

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
