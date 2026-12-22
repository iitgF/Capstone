"""Contract switch days for Yahoo's joined front-month futures series.

Yahoo's "=F" series follow the front contract and move to the next one after
the front contract's last trading day. The price change on that first day
compares two different contracts, so it is not a market move.

This module works out each contract's last trading day from the exchange's
rule, using the series' own dates as the trading calendar, and marks the next
trading day as a switch day. `clean_returns` then sets the return on switch
days to missing, and builds 5 and 20 day returns by adding up daily returns,
never by differencing the joined price.

The rules below are written from general knowledge of the contract
specifications and have NOT yet been checked against the exchange rulebooks
(step 1 of the plan). `profile` is the empirical check: if a rule is right,
the average absolute return on offset 0 stands out from its neighbours.

Usage:
    python -m t10.rolls          # prints the check for every futures series
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from t10.prices import OUT, load_config

# Month codes: F G H J K M N Q U V X Z = Jan..Dec
ALL = list(range(1, 13))
HKNUZ = [3, 5, 7, 9, 12]

# rule: (contract months, kind, n)
#   "nth_last_prev"   nth-last trading day of the month BEFORE the contract month
#   "nth_last"        nth-last trading day of the contract month
#   "before_day"      last trading day strictly before calendar day n of the contract month
#   "before_25_prev"  3 trading days before the 25th of the month before the contract month
#   "nth"             nth trading day of the contract month
RULES: dict[str, tuple[list[int], str, int]] = {
    "natural_gas": (ALL, "nth_last_prev", 3),
    "crude_oil": (ALL, "before_25_prev", 3),
    "corn": (HKNUZ, "before_day", 15),
    "wheat": (HKNUZ, "before_day", 15),
    "soybeans": ([1, 3, 5, 7, 8, 9, 11], "before_day", 15),
    "coffee": (HKNUZ, "nth_last", 9),
    "cocoa": (HKNUZ, "nth_last", 12),
    "cotton": ([3, 5, 7, 10, 12], "nth_last", 17),
    "copper": (ALL, "nth_last", 3),
    "gold": (ALL, "nth_last", 3),
    "lean_hogs": ([2, 4, 5, 6, 7, 8, 10, 12], "nth", 10),
}


def last_trading_days(name: str, days: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Each contract's last trading day, on the series' own calendar."""
    months, kind, n = RULES[name]
    by_month = pd.Series(days, index=days.to_period("M")).groupby(level=0).apply(list)
    out = []
    for per, dlist in by_month.items():
        contract = per + 1 if kind.endswith("_prev") else per
        if contract.month not in months:
            continue
        if kind in ("nth_last_prev", "nth_last"):
            if len(dlist) >= n:
                out.append(dlist[-n])
        elif kind == "nth":
            if len(dlist) >= n:
                out.append(dlist[n - 1])
        elif kind == "before_day":
            before = [d for d in dlist if d.day < n]
            if before:
                out.append(before[-1])
        elif kind == "before_25_prev":
            upto = [d for d in dlist if d.day <= 25]
            if not upto:
                continue
            # if the 25th is not a trading day, count from the last one before it
            if len(upto) > n:
                out.append(upto[-1 - n])
    return pd.DatetimeIndex(out)


def switch_days(name: str, days: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """First trading day after each last trading day."""
    ltd = last_trading_days(name, days)
    pos = days.searchsorted(ltd) + 1
    return days[pos[pos < len(days)]]


def clean_returns(name: str, df: pd.DataFrame, horizons=(1, 5, 20)) -> pd.DataFrame:
    """Daily log returns with switch days set to missing, and forward sums.

    ret        log return from the previous close to this close
    is_switch  True on a contract switch day (ret is missing there)
    fwd_h      sum of the next h daily returns, skipping missing ones
    fwd_h_n    how many of those h days were missing
    Non-positive prices (crude oil, 20 April 2020) give missing returns.
    """
    close = df["close"].where(df["close"] > 0)
    out = pd.DataFrame({"close": df["close"], "ret": np.log(close).diff()})
    out["is_switch"] = False
    if name in RULES:
        out.loc[switch_days(name, df.index), "is_switch"] = True
        out.loc[out["is_switch"], "ret"] = np.nan
    for h in horizons:
        nxt = out["ret"].shift(-1)
        rev = nxt[::-1]
        out[f"fwd_{h}"] = rev.rolling(h, min_periods=1).sum()[::-1]
        out[f"fwd_{h}_n"] = rev.isna().rolling(h, min_periods=1).sum()[::-1]
        out.loc[out.index[-h:], [f"fwd_{h}", f"fwd_{h}_n"]] = np.nan
    return out


def profile(name: str, df: pd.DataFrame, span: int = 3) -> pd.DataFrame:
    """Mean absolute raw return by trading-day offset from the switch day."""
    raw = np.log(df["close"].where(df["close"] > 0)).diff().abs()
    pos = df.index.get_indexer(switch_days(name, df.index))
    rows = {}
    for k in range(-span, span + 1):
        p = pos + k
        p = p[(p > 0) & (p < len(raw))]
        rows[k] = raw.iloc[p].mean()
    s = pd.Series(rows, name=name)
    return (s / raw.mean()).round(2)  # 1.0 = an ordinary day


def main() -> None:
    series = load_config()["series"]
    table = []
    for name, spec in series.items():
        path = OUT / f"{name}.csv"
        if name not in RULES or not path.exists():
            continue
        df = pd.read_csv(path, index_col=0, parse_dates=True)
        table.append(profile(name, df))
    print("Mean absolute return relative to an ordinary day, by offset from the switch day")
    print(pd.DataFrame(table).to_string())


if __name__ == "__main__":
    main()
