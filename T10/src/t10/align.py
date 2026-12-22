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

    fc_*    the 00 UTC forecast issued on that date (from 1 October 2020).
            T10 prices settle 10 hours or more after it is published, so the
            same day's forecast is safe to use. Columns, for temperature
            (tmean, deg C) and rain (mm per day):
              fc_<x>        average over the next 10 days, control run
              fc_<x>_ens    the same from the average of the 31 runs
              fc_<x>_sd     average spread between the 31 runs
              fc_<x>_rev    revision since the previous trading day's run:
                            the average change over the days both runs cover
              fc_<x>_rev_ens  the same from the 31-run average
    fc_rev_days   how many days the two runs had in common (9 normally, fewer
                  after weekends and holidays)

Forecasts are raw values. Subtracting the seasonal normal is done in the
feature step, with normals taken from earlier years only.
"""
from __future__ import annotations

import pandas as pd
import yaml

from t10 import rolls
from t10.prices import OUT as PRICES, ROOT, load_config
from t10.weather_actual import DELAY_DAYS, OUT as WEATHER, REGIONS

ALIGNED = ROOT / "data" / "aligned"
FORECASTS = ROOT / "data" / "forecasts_recent"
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


def forecast_features(fc: pd.DataFrame, trading_days: pd.DatetimeIndex) -> pd.DataFrame:
    """Outlook and revision features, one row per trading day with a forecast."""
    cols = ["tmean_ctrl", "tmean_mean", "tmean_sd", "rain_ctrl", "rain_mean", "rain_sd"]
    wide = fc.pivot(index="init_date", columns="day_ahead", values=cols)
    out = pd.DataFrame(index=wide.index)
    for x in ("tmean", "rain"):
        out[f"fc_{x}"] = wide[f"{x}_ctrl"].mean(axis=1)
        out[f"fc_{x}_ens"] = wide[f"{x}_mean"].mean(axis=1)
        out[f"fc_{x}_sd"] = wide[f"{x}_sd"].mean(axis=1)
    out = out[out.index.isin(trading_days)]
    days = out.index
    prev = pd.Series(days, index=days).shift(1)
    rev = {f"fc_{x}_rev{sfx}": [] for x in ("tmean", "rain") for sfx in ("", "_ens")}
    common = []
    for day in days:
        p = prev[day]
        gap = (day - p).days if pd.notna(p) else None
        if gap is None or gap >= 10 or p not in wide.index:
            for k in rev:
                rev[k].append(float("nan"))
            common.append(0)
            continue
        n = 10 - gap  # valid dates covered by both runs
        common.append(n)
        for x in ("tmean", "rain"):
            for sfx, col in (("", f"{x}_ctrl"), ("_ens", f"{x}_mean")):
                new = wide.loc[day, col].to_numpy()[:n]
                old = wide.loc[p, col].to_numpy()[gap:gap + n]
                rev[f"fc_{x}_rev{sfx}"].append(float((new - old).mean()))
    for k, v in rev.items():
        out[k] = v
    out["fc_rev_days"] = common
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
        ffile = FORECASTS / f"{region}.csv"
        if ffile.exists():
            fc = pd.read_csv(ffile, parse_dates=["init_date", "valid_date"])
            out = out.join(forecast_features(fc, out.index), how="left")
        out.to_csv(ALIGNED / f"{name}.csv", float_format="%.6g")
        rows.append({
            "series": name, "status": "ok", "weather_region": region,
            "first": out.index[0].date(), "last": out.index[-1].date(), "days": len(out),
            "switch_days": int(out["is_switch"].sum()),
            "days_with_return": int(out["ret"].notna().sum()),
            "days_with_known_weather": int(out["wxk_tmean"].notna().sum()),
            "days_with_forecast": int(out["fc_tmean"].notna().sum()) if "fc_tmean" in out else 0,
        })
    summary = pd.DataFrame(rows)
    summary.to_csv(ALIGNED / "_summary.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
