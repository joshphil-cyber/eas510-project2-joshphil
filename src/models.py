"""Pipelines. All preprocessing lives INSIDE the pipeline, so it is re-fit on
each training fold only (no leakage from validation/test rows)."""
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

import config
from src.data import FEATURE_SETS
from sklearn.tree import DecisionTreeClassifier


def build_pipeline(model, feature_set, mode, seed):
    num, cat = FEATURE_SETS[feature_set]
    imp = SimpleImputer(strategy="median")
    if model == "logreg":
        num_t = Pipeline([("imp", imp), ("sc", StandardScaler())])
        cat_t = OneHotEncoder(handle_unknown="infrequent_if_exist",
                              min_frequency=config.RARE_CATEGORY_MIN_COUNT)
        clf = LogisticRegression(class_weight="balanced", max_iter=2000, random_state=seed)
    else:
        num_t = imp
        cat_t = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1,
                               min_frequency=config.RARE_CATEGORY_MIN_COUNT)
        if model == "tree":
            clf = DecisionTreeClassifier(class_weight="balanced", random_state=seed)
        else:
            clf = RandomForestClassifier(n_estimators=config.RF_TREES[mode],
                                         class_weight="balanced_subsample",
                                         n_jobs=-1, random_state=seed)
    pre = ColumnTransformer([("num", num_t, num), ("cat", cat_t, cat)])
    return Pipeline([("pre", pre), ("clf", clf)])
