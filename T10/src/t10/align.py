"""Build one aligned daily table per T10 series: prices, returns and weather.

Usage:
    python -m t10.align

Reads data/prices/ and data/weather_actual/ and writes data/aligned/<series>.csv
with one row per trading day:

    close, ret, is_switch, fwd_1, fwd_5, fwd_20 (and fwd_*_n)
        from t10.rolls.clean_returns
    wx_*    the region's weather on that same UTC date. NOT known on that
            date: ERA5 arrives about five days late. Use only to explain past
            price moves.
    wxk_*   the latest weather that had been published by that date (the
            value for date - 6 days). Safe to use for prediction.
    wxk_date  the weather date the wxk_* values describe.

Archived forecasts are not in these tables yet.
"""
from __future__ import annotations

import pandas as pd
import yaml

from t10 import rolls
from t10.prices import OUT as PRICES, ROOT, load_config
from t10.weather_actual import DELAY_DAYS, OUT as WEATHER, REGIONS

ALIGNED = ROOT / "data" / "aligned"
SHORT = {
    "temperature_2m_mean": "tmean",
    "temperature_2m_max": "tmax",
    "temperature_2m_min": "tmin",
    "precipitation_sum": "rain",
    "wind_speed_10m_max": "wind",
}


def region_of(name: str, cfg: dict) -> str | None:
    if name in cfg["regions"]:
        return name
    return cfg.get("reuse", {}).get(name)


def align_one(name: str, prices: pd.DataFrame, weather: pd.DataFrame) -> pd.DataFrame:
    out = rolls.clean_returns(name, prices)
    wx = weather[list(SHORT)].rename(columns=SHORT)
    same_day = wx.add_prefix("wx_")
    known = wx.copy()
    known["date_described"] = known.index
    known.index = known.index + pd.Timedelta(days=DELAY_DAYS)  # index = first usable date
    known = known.rename(columns={"date_described": "date"}).add_prefix("wxk_")
    out = out.join(same_day, how="left").join(known, how="left")
    out.index.name = "date"
    return out


def main() -> None:
    series = load_config()["series"]
    regions = yaml.safe_load(REGIONS.read_text())
    ALIGNED.mkdir(parents=True, exist_ok=True)
    rows = []
    for name in series:
        region = region_of(name, regions)
        pfile = PRICES / f"{name}.csv"
        wfile = WEATHER / f"{region}.csv" if region else None
        if not pfile.exists() or wfile is None or not wfile.exists():
            rows.append({"series": name, "status": "missing prices" if not pfile.exists() else "missing weather"})
            continue
        prices = pd.read_csv(pfile, index_col=0, parse_dates=True)
        weather = pd.read_csv(wfile, index_col=0, parse_dates=True)
        out = align_one(name, prices, weather)
        out.to_csv(ALIGNED / f"{name}.csv", float_format="%.6g")
        rows.append({
            "series": name, "status": "ok", "weather_region": region,
            "first": out.index[0].date(), "last": out.index[-1].date(), "days": len(out),
            "switch_days": int(out["is_switch"].sum()),
            "days_with_return": int(out["ret"].notna().sum()),
            "days_with_known_weather": int(out["wxk_tmean"].notna().sum()),
        })
    summary = pd.DataFrame(rows)
    summary.to_csv(ALIGNED / "_summary.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
