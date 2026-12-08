"""All seeds, paths, split settings and hyperparameter grids live here."""
from pathlib import Path

ROOT = Path(__file__).parent
SEED = 42

# ---- data locations -------------------------------------------------------
RAW_CSV = ROOT / "data" / "raw" / "rba-dataset.csv"          # NOT committed (~GBs)
SAMPLE_CSV = ROOT / "data" / "sample" / "rba_sample.csv.gz"  # committed
FULL_CSV = ROOT / "data" / "full" / "rba_subset.csv.gz"      # NOT committed
ZENODO_URL = "https://zenodo.org/records/6782156/files/rba-dataset.zip"

# ---- subset construction (see data/download.py) ---------------------------
# Whole USERS are sampled (so each user's login history stays intact), and
# EVERY user with an account-takeover login is always kept.
SAMPLE_USER_FRAC = 0.003   # sample is nested inside the full subset
FULL_USER_FRAC = 0.01

# ---- evaluation ----------------------------------------------------------
OUTER_FOLDS = 5            # outer test folds (grouped by user, stratified on label)
INNER_FOLDS = 3            # inner CV for hyperparameters + threshold
N_REPEATS = {"sample": 1, "full": 1}   # repeats of the outer CV with new shuffles
ALERT_BUDGET = 0.01        # "recall@1%": share of logins an analyst can review
MIN_POSITIVES = 15         # refuse to run with fewer takeover rows than this

# ---- models ---------------------------------------------------------------
RF_TREES = {"sample": 40, "full": 100}
GRIDS = {
    "logreg": {"clf__C": [0.1, 1.0, 10.0]},
    "tree": {"clf__max_depth": [4, 8, 16], "clf__min_samples_leaf": [5]},
    "forest": {"clf__min_samples_leaf": [2, 10]},
}
FEATURE_SETS = ["basic", "history", "history+attackip"]
MODELS = ["logreg", "tree", "forest"]
RARE_CATEGORY_MIN_COUNT = 20   # categories rarer than this are pooled as "infrequent"
