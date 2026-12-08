# ML Suspicious Login Detector — EAS 510 Project 2
**Author:** Josh Philip (NETID: joshphil) · **Report:** [report.md](report.md)

Can supervised ML separate account-takeover (ATO) logins from normal logins in the
Risk-Based Authentication (RBA) login dataset (Wiefling et al., 2022)? I compare Logistic
Regression (baseline), Decision Tree and Random Forest, with and without per-user *history*
features, using nested, user-grouped, stratified cross-validation.

**Results summary:** <FILL IN 2–3 lines with real numbers from results/full/metrics_summary.csv>

## Environment
Tested on Python 3.12.3, Ubuntu (Windows Subsystem for Linux). Dependencies are pinned in `requirements.txt`
(numpy, pandas, scikit-learn, scipy, matplotlib). No system packages, GPU, network or credentials needed for the sample run.

## Sample run (default, no downloads)
```bash
python -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```
Writes metrics, figures and error tables to `results/sample/`. Expected runtime: 285 seconds (4 min 45 sec) on 8 cores;
peak memory < 2 GB. Sample metrics are in `results/sample/metrics_summary.csv`; small variation across
machines/library versions is possible (the sample has few positives, so one flipped prediction moves recall noticeably).

**Results summary**: The expected values differ by ±0.02 across machines. The sample has only 140 takeover rows, so one changed prediction can significantly affect recall.

**Sample Data** (Functionality check; report.md will explain results in more detail)
| Model | Feature Set | AP Mean | AP SD | ROC-AUC Mean | ROC-AUC SD | Recall @ 1% | Precision | Recall | F1 | TP | FP | FN | TN | Accuracy | False Alarm Rate |
|:------|:------------|--------:|------:|-------------:|-----------:|-----------:|----------:|-------:|---:|---:|---:|---:|---:|---------:|-----------------:|
| LogReg | Basic | 0.1852 | 0.0557 | 0.9685 | 0.0159 | 0.5857 | 0.1798 | 0.5857 | 0.2752 | 82 | 374 | 58 | 41266 | 0.9897 | 0.0090 |
| Tree | Basic | 0.1422 | 0.0523 | 0.8793 | 0.0748 | 0.4857 | 0.2008 | 0.3643 | 0.2589 | 51 | 203 | 89 | 41437 | 0.9930 | 0.0049 |
| Forest | Basic | 0.2347 | 0.0595 | 0.9343 | 0.0343 | 0.5643 | 0.2526 | 0.3500 | 0.2934 | 49 | 145 | 91 | 41495 | 0.9944 | 0.0035 |
| LogReg | History | 0.4674 | 0.0410 | 0.9768 | 0.0137 | 0.7714 | 0.4875 | 0.5571 | 0.5200 | 78 | 82 | 62 | 41558 | 0.9966 | 0.0020 |
| Tree | History | 0.3922 | 0.1443 | 0.7944 | 0.0410 | 0.5857 | 0.5870 | 0.3857 | 0.4655 | 54 | 38 | 86 | 41602 | 0.9970 | 0.0009 |
| Forest | History | 0.5751 | 0.0895 | 0.9444 | 0.0186 | 0.7286 | 0.6341 | 0.5571 | 0.5932 | 78 | 45 | 62 | 41595 | 0.9974 | 0.0011 |
| LogReg | History + Attack IP | 0.4340 | 0.0685 | 0.9762 | 0.0131 | 0.7429 | 0.4469 | 0.5714 | 0.5016 | 80 | 99 | 60 | 41541 | 0.9962 | 0.0024 |
| Tree | History + Attack IP | 0.3779 | 0.1314 | 0.7906 | 0.0367 | 0.5714 | 0.6071 | 0.3643 | 0.4554 | 51 | 33 | 89 | 41607 | 0.9971 | 0.0008 |
| Forest | History + Attack IP | 0.5924 | 0.0704 | 0.9446 | 0.0225 | 0.7071 | 0.6134 | 0.5214 | 0.5637 | 73 | 46 | 67 | 41594 | 0.9973 | 0.0011 |

## Full experiment (numbers in report.md)
```bash
python data/download.py          # ~GB download from Zenodo (CC BY 4.0), builds data/sample and data/full
python main.py --full            # writes results/full/
```
Use `python data/download.py --skip-download` if `data/raw/rba-dataset.csv` already exists.
Data: Wiefling, Jørgensen, Thunem, Lo Iacono (2022), Zenodo doi:10.5281/zenodo.6782155, v1.0.0, retrieved <DATE>.

## Sample selection
Whole **users** are sampled (history stays intact) by a deterministic hash of User ID; **every user with an ATO login is always kept**
(ATO is extremely rare, so ordinary random sampling would lose almost all positives). Only successful logins are kept.
Sample ⊂ full subset. Counts: `data/sample/selection_info.json`. The sample has the same positives as the full subset but far fewer normal logins.

## Layout
`main.py` entry point · `config.py` seeds/grids/paths · `src/` data, features, models, evaluation · `data/` sample + download script ·
`results/` outputs · `tests/` smoke test on **synthetic** data (code check only, never evidence).
