"""Loading, cleaning and causal feature construction."""
import numpy as np
import pandas as pd

NUM_BASIC = ["hour_sin", "hour_cos", "dow", "is_weekend", "rtt_ms", "rtt_missing"]
CAT_BASIC = ["country", "asn", "browser", "os", "device"]
NUM_HISTORY = ["is_first_login", "log_prior_logins", "log_secs_since_prev",
               "new_country", "new_asn", "new_browser", "new_os", "new_device_combo",
               "frac_prior_same_country", "frac_prior_same_asn"]
FEATURE_SETS = {
    "basic": (NUM_BASIC, CAT_BASIC),
    "history": (NUM_BASIC + NUM_HISTORY, CAT_BASIC),
    "history+attackip": (NUM_BASIC + NUM_HISTORY + ["is_attack_ip"], CAT_BASIC),
}


def _flag(s):
    return s.astype(str).str.strip().str.lower().eq("true")


def load_and_clean(path):
    """Return (clean_df, report). One row = one successful login."""
    raw = pd.read_csv(path)
    need = {"User ID", "Login Timestamp", "Round-Trip Time [ms]", "Country", "ASN",
            "Browser Name and Version", "OS Name and Version", "Device Type",
            "Login Successful", "Is Attack IP", "Is Account Takeover"}
    missing = need - set(raw.columns)
    if missing:
        raise ValueError(f"Input is missing expected columns: {sorted(missing)}")
    rep = {"rows_loaded": int(len(raw)),
           "missing_before": {c: int(raw[c].isna().sum()) for c in sorted(need)}}
    df = raw[raw["Login Successful"].pipe(_flag)].copy()
    rep["rows_after_successful_only"] = int(len(df))
    df["ts"] = pd.to_datetime(df["Login Timestamp"], errors="coerce")
    df = df.dropna(subset=["User ID", "ts"])
    rep["rows_after_dropping_bad_user_or_timestamp"] = int(len(df))
    df = df.drop_duplicates()
    rep["rows_after_dedup"] = int(len(df))

    out = pd.DataFrame({"user": df["User ID"].to_numpy(), "ts": df["ts"].to_numpy()})
    out["y"] = _flag(df["Is Account Takeover"]).astype(int).to_numpy()
    out["is_attack_ip"] = _flag(df["Is Attack IP"]).astype(int).to_numpy()
    hour = out["ts"].dt.hour + out["ts"].dt.minute / 60
    out["hour_sin"] = np.sin(2 * np.pi * hour / 24)
    out["hour_cos"] = np.cos(2 * np.pi * hour / 24)
    out["dow"] = out["ts"].dt.dayofweek
    out["is_weekend"] = (out["dow"] >= 5).astype(int)
    rtt = pd.to_numeric(df["Round-Trip Time [ms]"], errors="coerce").to_numpy()
    out["rtt_missing"] = np.isnan(rtt).astype(int)
    out["rtt_ms"] = rtt                     # imputed later, inside CV folds
    out["country"] = df["Country"].fillna("unknown").astype(str).to_numpy()
    out["asn"] = df["ASN"].fillna(-1).astype(str).to_numpy()
    strip_ver = r"[\d\.\s]+$"               # drop trailing version numbers
    out["browser"] = df["Browser Name and Version"].fillna("unknown").astype(str) \
        .str.replace(strip_ver, "", regex=True).to_numpy()
    out["os"] = df["OS Name and Version"].fillna("unknown").astype(str) \
        .str.replace(strip_ver, "", regex=True).to_numpy()
    out["device"] = df["Device Type"].fillna("unknown").astype(str).to_numpy()

    out = out.sort_values(["ts", "user"], kind="mergesort").reset_index(drop=True)
    out = add_history_features(out)
    rep["rows_final"] = int(len(out))
    rep["users_final"] = int(out["user"].nunique())
    rep["takeover_rows"] = int(out["y"].sum())
    rep["takeover_rate"] = float(out["y"].mean())
    rep["attack_ip_rows"] = int(out["is_attack_ip"].sum())
    return out, rep


def add_history_features(df):
    """Causal per-user history: uses ONLY that user's strictly earlier logins.

    df must be sorted by time. cumcount() counts earlier rows, so the current
    login never sees itself or the future.
    """
    g = df.groupby("user", sort=False)
    prior = g.cumcount()                                   # logins before this one
    df["is_first_login"] = (prior == 0).astype(int)
    df["log_prior_logins"] = np.log1p(prior)
    prev = g["ts"].shift(1)
    secs = (df["ts"] - prev).dt.total_seconds()
    df["log_secs_since_prev"] = np.log1p(secs.fillna(secs.max() if secs.notna().any() else 0))
    df["device_combo"] = df["browser"] + "|" + df["os"] + "|" + df["device"]
    for col, name in [("country", "country"), ("asn", "asn"), ("browser", "browser"),
                      ("os", "os"), ("device_combo", "device_combo")]:
        same_before = df.groupby(["user", col], sort=False).cumcount()
        df[f"new_{name}"] = (same_before == 0).astype(int)
        if name in ("country", "asn"):
            df[f"frac_prior_same_{name}"] = np.where(prior > 0, same_before / prior.clip(lower=1), 0.0)
    return df.drop(columns="device_combo")
