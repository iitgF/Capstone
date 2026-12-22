import numpy as np
import pandas as pd

from t10 import align


def test_known_weather_is_six_days_old():
    days = pd.date_range("2021-01-01", "2021-03-31")
    weather = pd.DataFrame(
        {c: np.arange(len(days), dtype=float) for c in align.SHORT}, index=days
    )
    prices = pd.DataFrame({"close": 100.0 + np.arange(len(days))}, index=days)
    out = align.align_one("pork_belly", prices, weather)
    row = out.loc["2021-02-10"]
    assert row["wxk_date"] == pd.Timestamp("2021-02-04")
    # same-day weather is 6 steps ahead of what was known that day
    assert row["wx_tmean"] - row["wxk_tmean"] == 6
    # nothing was published for the first six days
    assert out["wxk_tmean"].iloc[:6].isna().all()


def test_revision_compares_the_same_valid_dates():
    # A forecast that says "valid day number" for every run has zero revision,
    # because both runs describe the same future days.
    rows = []
    for init in pd.date_range("2021-01-04", "2021-01-15"):
        for d in range(10):
            v = float((init + pd.Timedelta(days=d)).dayofyear)
            rows.append((init, d, init + pd.Timedelta(days=d), v, v, 0.0, v, v, 0.0))
    fc = pd.DataFrame(rows, columns=["init_date", "day_ahead", "valid_date", "tmean_ctrl",
                                     "tmean_mean", "tmean_sd", "rain_ctrl", "rain_mean", "rain_sd"])
    trading = pd.bdate_range("2021-01-04", "2021-01-15")
    out = align.forecast_features(fc, trading)
    assert (out["fc_tmean_rev"].dropna().abs() < 1e-9).all()
    assert out.loc["2021-01-05", "fc_rev_days"] == 9
    assert out.loc["2021-01-11", "fc_rev_days"] == 7  # Monday against Friday
    # the outlook itself rises by one a day
    assert out.loc["2021-01-06", "fc_tmean"] - out.loc["2021-01-05", "fc_tmean"] == 1
