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
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python main.py
```
Writes metrics, figures and error tables to `results/sample/`. Expected runtime: <FILL> min on <FILL cores>;
peak memory < 2 GB. Sample metrics are in `results/sample/metrics_summary.csv`; small variation across
machines/library versions is possible (the sample has few positives, so one flipped prediction moves recall noticeably).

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
