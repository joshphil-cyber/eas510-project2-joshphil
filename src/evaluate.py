"""Nested, grouped, stratified evaluation.

Outer loop : StratifiedGroupKFold (groups = user) -> untouched test folds.
Inner loop : GridSearchCV (scoring = average precision) on the outer-TRAIN part
             picks hyperparameters; out-of-fold inner predictions pick the
             decision threshold (max F1). The test fold is used once, for scoring.
"""
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold, cross_val_predict

import config
from src.data import FEATURE_SETS
from src.models import build_pipeline


def best_f1_threshold(y, score):
    order = np.argsort(-score)
    ys = y[order]
    tp = np.cumsum(ys)
    k = np.arange(1, len(ys) + 1)
    f1 = 2 * tp / (k + ys.sum())
    i = int(np.argmax(f1))
    return float(score[order][i])


def recall_at_budget(y, score, frac):
    k = max(1, int(round(frac * len(y))))
    top = np.argsort(-score)[:k]
    return float(y[top].sum() / max(1, y.sum()))


def run_config(df, model, feature_set, mode, seed, repeat):
    num, cat = FEATURE_SETS[feature_set]
    X = df[num + cat]
    y = df["y"].to_numpy()
    groups = df["user"].to_numpy()
    outer = StratifiedGroupKFold(config.OUTER_FOLDS, shuffle=True, random_state=seed + repeat)
    rows, preds = [], []
    for fold, (tr, te) in enumerate(outer.split(X, y, groups)):
        base = build_pipeline(model, feature_set, mode, seed)
        inner = StratifiedGroupKFold(config.INNER_FOLDS, shuffle=True, random_state=seed)
        gs = GridSearchCV(base, config.GRIDS[model], scoring="average_precision",
                          cv=inner.split(X.iloc[tr], y[tr], groups[tr]), refit=True)
        gs.fit(X.iloc[tr], y[tr])
        best = clone(gs.best_estimator_)
        inner2 = StratifiedGroupKFold(config.INNER_FOLDS, shuffle=True, random_state=seed + 1)
        oof = cross_val_predict(best, X.iloc[tr], y[tr], method="predict_proba",
                                cv=inner2.split(X.iloc[tr], y[tr], groups[tr]))[:, 1]
        thr = best_f1_threshold(y[tr], oof)
        score = gs.best_estimator_.predict_proba(X.iloc[te])[:, 1]
        yt = y[te]
        pred = (score >= thr).astype(int)
        tp, fp = int(((pred == 1) & (yt == 1)).sum()), int(((pred == 1) & (yt == 0)).sum())
        fn, tn = int(((pred == 0) & (yt == 1)).sum()), int(((pred == 0) & (yt == 0)).sum())
        rows.append(dict(model=model, feature_set=feature_set, repeat=repeat, fold=fold,
                         n_test=len(te), n_test_pos=int(yt.sum()),
                         ap=average_precision_score(yt, score),
                         roc_auc=roc_auc_score(yt, score),
                         recall_at_budget=recall_at_budget(yt, score, config.ALERT_BUDGET),
                         threshold=thr, tp=tp, fp=fp, fn=fn, tn=tn,
                         best_params=str(gs.best_params_)))
        preds.append(pd.DataFrame({"row": te, "score": score, "pred": pred, "y": yt,
                                   "model": model, "feature_set": feature_set,
                                   "repeat": repeat, "fold": fold}))
    return rows, pd.concat(preds)


def summarize(fold_df):
    out = []
    for (m, f), g in fold_df.groupby(["model", "feature_set"], sort=False):
        tp, fp, fn, tn = g[["tp", "fp", "fn", "tn"]].sum()
        p = tp / max(1, tp + fp); r = tp / max(1, tp + fn)
        out.append(dict(model=m, feature_set=f,
                        AP_mean=g.ap.mean(), AP_sd=g.ap.std(),
                        ROC_AUC_mean=g.roc_auc.mean(), ROC_AUC_sd=g.roc_auc.std(),
                        recall_at_1pct_mean=g.recall_at_budget.mean(),
                        precision=p, recall=r, f1=2 * p * r / max(1e-12, p + r),
                        TP=int(tp), FP=int(fp), FN=int(fn), TN=int(tn),
                        accuracy=(tp + tn) / (tp + fp + fn + tn),
                        false_alarm_rate=fp / max(1, fp + tn)))
    return pd.DataFrame(out)
