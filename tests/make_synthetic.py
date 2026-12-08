"""SYNTHETIC stand-in (NOT real RBA data) used only to smoke-test the code path.
Never use its output as evidence about the real dataset."""
import sys
import numpy as np
import pandas as pd

def make(path, n_users=6000, n_ato=40, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    countries = ["NO", "SE", "DE", "US", "RU", "NG", "BR", "PL"]
    for u in range(n_users):
        home = rng.choice(countries[:3], p=[.8, .1, .1]); asn = int(rng.integers(100, 160))
        br, os_ = rng.choice(["Chrome", "Firefox", "Safari"]), rng.choice(["Windows", "macOS", "Android"])
        n = 1 + rng.poisson(3)
        t0 = pd.Timestamp("2020-03-01") + pd.Timedelta(days=int(rng.integers(0, 300)))
        for k in range(n):
            ts = t0 + pd.Timedelta(days=float(rng.exponential(5)) * k, hours=float(rng.normal(14, 3)))
            rows.append([u, ts, rng.normal(200, 50), home, asn, br, os_, "mobile", False, False])
    df = pd.DataFrame(rows, columns=["User ID", "Login Timestamp", "Round-Trip Time [ms]", "Country", "ASN",
                                     "Browser Name and Version", "OS Name and Version", "Device Type",
                                     "Is Attack IP", "Is Account Takeover"])
    victims = rng.choice(n_users, n_ato, replace=False)
    for u in victims:
        i = df.index[df["User ID"] == u][-1]
        noisy = rng.random() < .7
        if noisy:
            df.loc[i, ["Country", "ASN", "Browser Name and Version"]] = [rng.choice(countries[3:]), int(rng.integers(900, 990)), "Edge 99.0"]
        df.loc[i, "Is Attack IP"] = rng.random() < .5
        df.loc[i, "Is Account Takeover"] = True
    df["Login Successful"] = True
    df = df[["User ID", "Login Timestamp", "Round-Trip Time [ms]", "Country", "ASN",
             "Browser Name and Version", "OS Name and Version", "Device Type",
             "Login Successful", "Is Attack IP", "Is Account Takeover"]]
    df["Browser Name and Version"] = df["Browser Name and Version"] + " 90.0"
    df["OS Name and Version"] = df["OS Name and Version"] + " 10"
    df.to_csv(path, index=False)

if __name__ == "__main__":
    make(sys.argv[1])
