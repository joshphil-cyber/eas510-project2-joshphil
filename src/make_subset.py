"""Build the bundled sample and the larger 'full' subset from the raw RBA CSV.

Streams the (multi-GB) raw file in chunks; never loads it whole.
Sampling unit = USER. Every user with an account-takeover (ATO) login is kept,
plus a deterministic hash-based fraction of all other users. The sample is
nested inside the full subset (same hash, smaller fraction).
Only successful logins are kept (the proposal's task: classify a login that
already authenticated successfully).
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

USECOLS = ["User ID", "Login Timestamp", "Round-Trip Time [ms]", "Country", "ASN",
           "Browser Name and Version", "OS Name and Version", "Device Type",
           "Login Successful", "Is Attack IP", "Is Account Takeover"]
CHUNK = 1_000_000


def _flag(s):
    return s.astype(str).str.strip().str.lower().eq("true")


def _bucket(user_ids):
    # deterministic 0..9999 bucket per user id (stable across runs/machines)
    return pd.util.hash_pandas_object(user_ids, index=False).to_numpy() % 10_000


def build(raw_csv=config.RAW_CSV, sample_out=config.SAMPLE_CSV, full_out=config.FULL_CSV):
    raw_csv = Path(raw_csv)
    print(f"[pass 1] finding account-takeover users in {raw_csv} ...")
    ato_users, n_rows = set(), 0
    for ch in pd.read_csv(raw_csv, usecols=["User ID", "Is Account Takeover"], chunksize=CHUNK):
        n_rows += len(ch)
        ato_users.update(ch.loc[_flag(ch["Is Account Takeover"]), "User ID"].tolist())
    print(f"  raw rows: {n_rows:,}; users with a takeover login: {len(ato_users)}")

    full_cut = int(config.FULL_USER_FRAC * 10_000)
    sample_cut = int(config.SAMPLE_USER_FRAC * 10_000)
    parts = []
    print("[pass 2] collecting successful logins of selected users ...")
    for ch in pd.read_csv(raw_csv, usecols=USECOLS, chunksize=CHUNK):
        ch = ch[_flag(ch["Login Successful"])]
        b = _bucket(ch["User ID"])
        keep = (b < full_cut) | ch["User ID"].isin(ato_users).to_numpy()
        ch = ch[keep].copy()
        ch["_bucket"] = b[keep]
        parts.append(ch)
    full = pd.concat(parts, ignore_index=True)
    is_ato_user = full["User ID"].isin(ato_users)
    sample = full[(full["_bucket"] < sample_cut) | is_ato_user]
    for df, path in ((full, full_out), (sample, sample_out)):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        df.drop(columns="_bucket").to_csv(path, index=False)
    info = {}
    for name, df in (("full", full), ("sample", sample)):
        y = _flag(df["Is Account Takeover"])
        info[name] = dict(rows=int(len(df)), users=int(df["User ID"].nunique()),
                          takeover_rows=int(y.sum()))
    info["raw_rows"] = n_rows
    info["takeover_users_in_raw"] = len(ato_users)
    Path(sample_out).parent.joinpath("selection_info.json").write_text(json.dumps(info, indent=2))
    print(json.dumps(info, indent=2))
    return info


if __name__ == "__main__":
    build()
