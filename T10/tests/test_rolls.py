import numpy as np
import pandas as pd

from t10 import rolls


def _frame():
    days = pd.bdate_range("2021-01-01", "2021-12-31")
    return pd.DataFrame({"close": np.linspace(100, 120, len(days))}, index=days)


def test_gas_switches_once_a_month():
    df = _frame()
    sw = rolls.switch_days("natural_gas", df.index)
    assert len(sw) == 12
    # third-last business day of January 2021 is the 27th, so the switch is the 28th
    assert pd.Timestamp("2021-01-28") in sw


def test_switch_day_return_is_missing_and_sums_skip_it():
    out = rolls.clean_returns("natural_gas", _frame())
    assert out.loc[out["is_switch"], "ret"].isna().all()
    day = pd.Timestamp("2021-01-27")  # the next day is a switch day
    assert out.loc[day, "fwd_5_n"] == 1
    expected = out["ret"].shift(-1).loc[day:].iloc[:5].sum()
    assert np.isclose(out.loc[day, "fwd_5"], expected)


def test_non_positive_price_gives_missing_return():
    df = _frame()
    df.iloc[10, 0] = -37.63
    out = rolls.clean_returns("crude_oil", df)
    assert np.isnan(out["ret"].iloc[10]) and np.isnan(out["ret"].iloc[11])
