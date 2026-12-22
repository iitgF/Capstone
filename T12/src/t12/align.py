"""Build the aligned daily table for T12: electricity price and weather.

Usage:
    python -m t12.align

Writes data/aligned/electricity.csv with one row per delivery day D:

    mean, min, max, intervals, negative_intervals, zone, fixed_utc
    change_eur  mean price of D minus mean price of D - 1 (prices can be
                negative, so percentage changes are not used)
    wx_*    weather on day D itself. Not known when the price was fixed.
    wxk_*   the latest actual weather published when the price was fixed, at
            noon on D - 1: the value for D - 7 (ERA5 is about five days late).
    wxk_date  the weather date the wxk_* values describe.
"""
from __future__ import annotations

import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
SHORT = {
    "temperature_2m_mean": "tmean", "temperature_2m_max": "tmax",
    "temperature_2m_min": "tmin", "precipitation_sum": "rain",
    "wind_speed_10m_max": "wind",
}
KNOWN_LAG_DAYS = 7  # fixed on D - 1, and ERA5 for a day is usable 6 days later


def main() -> None:
    prices = pd.read_csv(ROOT / "data" / "prices" / "electricity.csv", index_col=0, parse_dates=True)
    weather = pd.read_csv(ROOT / "data" / "weather_actual" / "electricity.csv", index_col=0, parse_dates=True)
    wx = weather[list(SHORT)].rename(columns=SHORT)
    out = prices.copy()
    out["change_eur"] = out["mean"].diff()
    known = wx.copy()
    known["date"] = known.index
    known.index = known.index + pd.Timedelta(days=KNOWN_LAG_DAYS)
    out = out.join(wx.add_prefix("wx_")).join(known.add_prefix("wxk_"))
    out.index.name = "delivery_date"
    dest = ROOT / "data" / "aligned"
    dest.mkdir(parents=True, exist_ok=True)
    out.to_csv(dest / "electricity.csv", float_format="%.6g")
    print("electricity", len(out), out.index[0].date(), out.index[-1].date(),
          "days with known weather", int(out["wxk_tmean"].notna().sum()))


if __name__ == "__main__":
    main()
