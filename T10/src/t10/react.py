"""Reaction test: does the day's return move with that morning's forecast revision?

Usage:
    python -m t10.react

Follows docs/protocol.md, which was committed before this was first run.
Reads data/aligned/ and data/forecasts_recent/ and writes to results/:

    reaction.csv         main test and second looks, one row per series and variant
    reaction_timing.csv  the same test with the revision of other days
    reaction_regions.csv the same test with every region's weather
    reaction_years.csv   the main regression year by year
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from t10.align import ALIGNED, FORECASTS, forecast_features
from t10.prices import ROOT

RESULTS = ROOT / "results"
START = "2020-10-01"
HAC_LAGS = 5
SHUFFLES = 999
SEED = 42
FDR = 0.10

# Months in which each series is tested (docs/protocol.md). None = all year.
MONTHS = {
    "natural_gas": [11, 12, 1, 2, 3],
    "gold": [11, 12, 1, 2, 3],
    "corn": [6, 7, 8],
    "wheat": [4, 5, 6],
    "soybeans": None,
    "coffee": [5, 6, 7, 8, 9],
    "cocoa": None,
    "crude_oil": [6, 7, 8, 9, 10, 11],
    "copper": None,
    "pork_belly": [6, 7, 8],
    "lean_hogs": [6, 7, 8],
}
FAMILY = ["coffee", "cocoa", "wheat", "corn", "soybeans", "natural_gas", "crude_oil", "copper", "pork_belly",
          "lean_hogs"]  # lean hogs added 22 Dec 2026 after the first run, see docs/protocol.md
REV = ["fc_tmean_rev", "fc_rain_rev"]


def ols_hac(y: np.ndarray, X: np.ndarray, lags: int = HAC_LAGS):
    """OLS coefficients and Newey-West covariance. X includes the constant."""
    n, k = X.shape
    xtx_inv = np.linalg.inv(X.T @ X)
    beta = xtx_inv @ X.T @ y
    e = y - X @ beta
    xe = X * e[:, None]
    s = xe.T @ xe
    for lag in range(1, lags + 1):
        w = 1 - lag / (lags + 1)
        g = xe[lag:].T @ xe[:-lag]
        s += w * (g + g.T)
    cov = xtx_inv @ s @ xtx_inv * n / (n - k)
    return beta, cov, e


def wald(beta: np.ndarray, cov: np.ndarray, idx: list[int]) -> float:
    b = beta[idx]
    return float(b @ np.linalg.solve(cov[np.ix_(idx, idx)], b))


def r2(y: np.ndarray, e: np.ndarray) -> float:
    return 1 - float(e @ e) / float(((y - y.mean()) ** 2).sum())


def design(df: pd.DataFrame, cols: list[str]):
    """y, X = [const, standardised revisions, lagged return] for complete rows."""
    d = df[["ret", "ret_lag"] + cols].dropna()
    y = d["ret"].to_numpy()
    z = d[cols].to_numpy()
    z = z / z.std(axis=0, ddof=1)
    X = np.column_stack([np.ones(len(d)), z, d["ret_lag"].to_numpy()])
    return d, y, X


def one_test(df: pd.DataFrame, cols: list[str], shuffles: int = 0, seed: int = SEED) -> dict:
    d, y, X = design(df, cols)
    if len(d) < 60:
        return {"days": len(d)}
    idx = list(range(1, 1 + len(cols)))
    beta, cov, e = ols_hac(y, X)
    w = wald(beta, cov, idx)
    base = np.delete(X, idx, axis=1)
    _, _, e0 = ols_hac(y, base)
    se = np.sqrt(np.diag(cov))
    out = {
        "days": len(d),
        "b_temp": beta[1], "t_temp": beta[1] / se[1],
        "b_rain": beta[2], "t_rain": beta[2] / se[2],
        "wald": w, "p": float(np.exp(-w / 2)) if len(cols) == 2 else np.nan,
        "r2_gain": r2(y, e) - r2(y, e0),
        "ret_sd": float(y.std(ddof=1)),
    }
    if shuffles:
        rng = np.random.default_rng(seed)
        months = d.index.month.to_numpy()
        groups = [np.flatnonzero(months == m) for m in np.unique(months)]
        hits = 0
        for _ in range(shuffles):
            perm = np.arange(len(d))
            for g in groups:
                perm[g] = rng.permutation(g)
            Xs = X.copy()
            Xs[:, idx] = X[perm][:, idx]
            bs, cs, _ = ols_hac(y, Xs)
            hits += wald(bs, cs, idx) >= w
        out["p_shuffle"] = (hits + 1) / (shuffles + 1)
    return out


def load(name: str) -> pd.DataFrame:
    df = pd.read_csv(ALIGNED / f"{name}.csv", index_col=0, parse_dates=True)
    df["ret_lag"] = df["ret"].shift(1).fillna(0.0)  # no return the day before (contract switch): 0
    return df.loc[START:]


def in_season(df: pd.DataFrame, name: str) -> pd.DataFrame:
    m = MONTHS[name]
    return df if m is None else df[df.index.month.isin(m)]


def benjamini_hochberg(p: pd.Series, q: float = FDR) -> pd.Series:
    s = p.sort_values()
    n = len(s)
    passed = s <= q * np.arange(1, n + 1) / n
    cut = passed[passed].index[-1] if passed.any() else None
    ok = pd.Series(False, index=p.index)
    if cut is not None:
        ok[s.index[: list(s.index).index(cut) + 1]] = True
    return ok


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    main_rows, timing, regions, years = [], [], [], []
    region_fc = {f.stem: pd.read_csv(f, parse_dates=["init_date", "valid_date"])
                 for f in sorted(FORECASTS.glob("*.csv"))}
    for name in MONTHS:
        df = load(name)
        season = in_season(df, name)
        main_rows.append({"series": name, "variant": "main", **one_test(season, REV, SHUFFLES)})
        main_rows.append({"series": name, "variant": "all months", **one_test(df, REV)})
        main_rows.append({"series": name, "variant": "31-run average",
                          **one_test(season, [c + "_ens" for c in REV])})
        for shift in (-2, -1, 0, 1, 2):  # +1 = the next trading day's revision
            d = df.copy()
            d[REV] = d[REV].shift(-shift)
            timing.append({"series": name, "revision_day": shift, **one_test(in_season(d, name), REV)})
        for region, fc in region_fc.items():
            d = df.drop(columns=[c for c in df if c.startswith("fc_")])
            d = d.join(forecast_features(fc, d.index)[REV], how="left")
            regions.append({"series": name, "region": region, **one_test(in_season(d, name), REV)})
        for year, d in season.groupby(season.index.year):
            years.append({"series": name, "year": year, **one_test(d, REV)})
    res = pd.DataFrame(main_rows)
    fam = res[(res.variant == "main") & res.series.isin(FAMILY)].set_index("series")["p"]
    res["passes_fdr"] = ""
    ok = benjamini_hochberg(fam)
    for s, v in ok.items():
        res.loc[(res.series == s) & (res.variant == "main"), "passes_fdr"] = "yes" if v else "no"
    res.to_csv(RESULTS / "reaction.csv", index=False, float_format="%.5g")
    pd.DataFrame(timing).to_csv(RESULTS / "reaction_timing.csv", index=False, float_format="%.5g")
    reg = pd.DataFrame(regions)
    reg["rank"] = reg.groupby("series")["wald"].rank(ascending=False)
    reg.to_csv(RESULTS / "reaction_regions.csv", index=False, float_format="%.5g")
    pd.DataFrame(years).to_csv(RESULTS / "reaction_years.csv", index=False, float_format="%.5g")
    pd.set_option("display.width", 200)
    print(res[res.variant == "main"].drop(columns="variant").to_string(index=False, float_format="%.4f"))


if __name__ == "__main__":
    main()
