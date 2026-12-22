"""Build one aligned daily table per T11 series: prices and weather.

Usage:
    python -m t11.align

Writes data/aligned/<series>.csv with one row per day that has a price:

    close      the price
    ret        log change from the previous day with a price
    gap_days   calendar days since the previous price (markets close, and
               onion and tomato prices are missing on some weekdays)
    wx_*       weather on that same UTC date. Not known that day.
    wxk_*      the latest actual weather already published (date - 6 days).
    wxk_date   the weather date the wxk_* values describe.

NOT yet handled, so do not model from `ret` as it stands:
- Chinese futures: Sina's series follow the most traded contract and do not
  mark the day it changes. Those days carry a false jump.
- Onions and tomatoes: a few prices look like typing errors.
"""
from __future__ import annotations

import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
DELAY_DAYS = 6
SHORT = {
    "temperature_2m_mean": "tmean", "temperature_2m_max": "tmax",
    "temperature_2m_min": "tmin", "precipitation_sum": "rain",
    "wind_speed_10m_max": "wind",
}


def align_one(prices: pd.DataFrame, weather: pd.DataFrame) -> pd.DataFrame:
    close = prices["close"].where(prices["close"] > 0)
    out = pd.DataFrame({"close": prices["close"], "ret": np.log(close).diff()})
    out["gap_days"] = out.index.to_series().diff().dt.days
    wx = weather[list(SHORT)].rename(columns=SHORT)
    known = wx.copy()
    known["date"] = known.index
    known.index = known.index + pd.Timedelta(days=DELAY_DAYS)
    out = out.join(wx.add_prefix("wx_")).join(known.add_prefix("wxk_"))
    out.index.name = "date"
    return out


def main() -> None:
    dest = ROOT / "data" / "aligned"
    dest.mkdir(parents=True, exist_ok=True)
    for pfile in sorted((ROOT / "data" / "prices").glob("*.csv")):
        name = pfile.stem
        wfile = ROOT / "data" / "weather_actual" / f"{name}.csv"
        if not wfile.exists():
            print(name, "missing weather")
            continue
        out = align_one(pd.read_csv(pfile, index_col=0, parse_dates=True),
                        pd.read_csv(wfile, index_col=0, parse_dates=True))
        out.to_csv(dest / f"{name}.csv", float_format="%.6g")
        print(name, len(out), out.index[0].date(), out.index[-1].date())


if __name__ == "__main__":
    main()
