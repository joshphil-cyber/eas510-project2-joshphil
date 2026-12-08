"""Single entry point.  python main.py          -> bundled sample (fast check)
                       python main.py --full   -> larger subset used in report.md
Optional: --data PATH --out DIR for custom inputs (used by tests/smoke_test.py)."""
import argparse
import json
import platform
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import precision_recall_curve
from sklearn.base import clone

import config
from src.data import FEATURE_SETS, load_and_clean
from src.evaluate import run_config, summarize
from src.models import build_pipeline


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--data", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    mode = "full" if a.full else "sample"
    data = Path(a.data) if a.data else (config.FULL_CSV if a.full else config.SAMPLE_CSV)
    out = Path(a.out) if a.out else config.ROOT / "results" / mode
    out.mkdir(parents=True, exist_ok=True)
    if not data.exists():
        raise SystemExit(f"{data} not found. Build it with: python data/download.py")
    t0 = time.time()
    np.random.seed(config.SEED)

    df, rep = load_and_clean(data)
    if rep["takeover_rows"] < config.MIN_POSITIVES:
        raise SystemExit(f"Only {rep['takeover_rows']} takeover rows; need >= {config.MIN_POSITIVES}.")
    rep.update(mode=mode, data_file=str(data), python=platform.python_version(),
               sklearn=sklearn.__version__, os=platform.platform())
    (out / "cleaning_report.json").write_text(json.dumps(rep, indent=2))
    print(f"[{mode}] {rep['rows_final']:,} successful logins, {rep['users_final']:,} users, "
          f"{rep['takeover_rows']} takeover rows ({rep['takeover_rate']:.4%})")

    fold_rows, preds = [], []
    for rpt in range(config.N_REPEATS[mode]):
        for fs in config.FEATURE_SETS:
            for m in config.MODELS:
                t = time.time()
                r, p = run_config(df, m, fs, mode, config.SEED, rpt)
                fold_rows += r; preds.append(p)
                print(f"  repeat {rpt} | {fs:<17} | {m:<7} done in {time.time()-t:5.1f}s")
    folds = pd.DataFrame(fold_rows)
    preds = pd.concat(preds)
    summ = summarize(folds)
    folds.to_csv(out / "fold_metrics.csv", index=False)
    summ.to_csv(out / "metrics_summary.csv", index=False)
    with open(out / "metrics_summary.md", "w") as f:
        f.write(summ.round(4).to_markdown(index=False) if _has_tabulate() else summ.round(4).to_string(index=False))
    pd.set_option("display.width", 200)
    print("\n=== Summary (higher is better for all except false_alarm_rate) ===")
    print(summ.round(3).to_string(index=False))

    _figures(summ, preds, df, out, mode)
    _errors(summ, preds, df, out)
    cfg = {k: str(v) for k, v in vars(config).items() if k.isupper()}
    (out / "run_config.json").write_text(json.dumps(cfg, indent=2))
    print(f"\nSaved to {out}  (total {time.time()-t0:.0f}s)")


def _has_tabulate():
    try:
        import tabulate  # noqa: F401
        return True
    except ImportError:
        return False


def _figures(summ, preds, df, out, mode):
    # 1) AP comparison
    fig, ax = plt.subplots(figsize=(8, 4.5))
    w = 0.25
    for i, m in enumerate(config.MODELS):
        s = summ[summ.model == m].set_index("feature_set").loc[config.FEATURE_SETS]
        ax.bar(np.arange(len(s)) + i * w, s.AP_mean, w, yerr=s.AP_sd.fillna(0), capsize=3, label=m)
    ax.set_xticks(np.arange(3) + w); ax.set_xticklabels(config.FEATURE_SETS)
    ax.set_ylabel("Average precision (higher = better)")
    ax.set_title(f"Model comparison, outer-CV test folds ({mode} data)")
    ax.legend(); fig.tight_layout(); fig.savefig(out / "model_comparison.png", dpi=150); plt.close(fig)
    # 2) pooled PR curves for the 'history' feature set
    fig, ax = plt.subplots(figsize=(6, 4.5))
    for m in config.MODELS:
        p = preds[(preds.model == m) & (preds.feature_set == "history") & (preds.repeat == 0)]
        pr, rc, _ = precision_recall_curve(p.y, p.score)
        ax.plot(rc, pr, label=m)
    ax.set_xlabel("Recall"); ax.set_ylabel("Precision"); ax.set_title("Pooled out-of-fold PR curves (history features)")
    ax.legend(); fig.tight_layout(); fig.savefig(out / "pr_curves_history.png", dpi=150); plt.close(fig)
    # 3) descriptive importances: refit best-guess default models on ALL data (not an evaluation)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    for ax, m in zip(axes, ["tree", "forest"]):
        pipe = build_pipeline(m, "history", mode, config.SEED)
        num, cat = FEATURE_SETS["history"]
        pipe.set_params(clf__min_samples_leaf=5, **({"clf__max_depth": 8} if m == "tree" else {}))
        pipe.fit(df[num + cat], df["y"])
        imp = pd.Series(pipe.named_steps["clf"].feature_importances_, index=num + cat).sort_values().tail(12)
        imp.plot.barh(ax=ax); ax.set_title(f"{m}: impurity importance (fit on all data; descriptive only)")
        ax.set_xlabel("Importance")
    fig.tight_layout(); fig.savefig(out / "feature_importance.png", dpi=150); plt.close(fig)


def _errors(summ, preds, df, out):
    best = summ.sort_values("AP_mean", ascending=False).iloc[0]
    p = preds[(preds.model == best.model) & (preds.feature_set == best.feature_set) & (preds.repeat == 0)]
    cols = ["user", "ts", "country", "asn", "browser", "os", "device", "is_attack_ip",
            "new_country", "new_asn", "new_device_combo", "is_first_login"]
    for name, mask in [("false_negatives", (p.y == 1) & (p.pred == 0)),
                       ("false_positives", (p.y == 0) & (p.pred == 1))]:
        e = p[mask].sort_values("score", ascending=False).head(50)
        e = pd.concat([e.reset_index(drop=True), df.iloc[e.row.to_numpy()][cols].reset_index(drop=True)], axis=1)
        e.to_csv(out / f"errors_{name}_{best.model}_{best.feature_set}.csv", index=False)


if __name__ == "__main__":
    main()
