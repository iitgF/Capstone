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
