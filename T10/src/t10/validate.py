"""Check the T10 data against independent sources.

Usage:
    python -m t10.validate              # all checks, writes results/validation_*.csv
    python -m t10.validate prices       # one group: prices, weather, forecasts or noaa

Nothing here changes the data. Each check compares a downloaded series with a
source that reached us by a different route:

    prices     internal consistency of every series; monthly averages against
               the World Bank's monthly prices (the "Pink Sheet"); daily
               futures closes against the US cash prices published by FRED
    weather    ERA5 grid points against the nearest weather station in NOAA's
               Global Historical Climatology Network (GHCN-Daily)
    forecasts  completeness of the GEFS archive, and its error against ERA5
               by days ahead (the error must grow with distance if the days
               ahead are labelled correctly); a sample of values against
               NOAA's own forecast files (needs the eccodes package)

Downloads are cached in the folder named by T10_VALIDATION_CACHE (default
data/_validation_cache, not committed).
"""
from __future__ import annotations

import io
import os
import pathlib
import sys

import numpy as np
import pandas as pd
import requests
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RESULTS = ROOT / "results"
CACHE = pathlib.Path(os.environ.get("T10_VALIDATION_CACHE", DATA / "_validation_cache"))

PINK_SHEET = ("https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/"
              "related/CMO-Historical-Data-Monthly.xlsx")
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"
GHCN = "https://noaa-ghcn-pds.s3.amazonaws.com/"

# series -> (World Bank column, factor that turns our unit into the World Bank's)
WORLD_BANK = {
    "coffee": ("Coffee, Arabica", 0.0220462),        # US cents/lb -> $/kg
    "cocoa": ("Cocoa", 0.001),                       # $/t -> $/kg
    "corn": ("Maize", 0.39368),                      # US cents/bushel (56 lb) -> $/t
    "soybeans": ("Soybeans", 0.36744),               # US cents/bushel (60 lb) -> $/t
    "wheat": ("Wheat, US HRW", 0.36744),
    "natural_gas": ("Natural gas, US", 1.0),         # $/MMBtu
    "crude_oil": ("Crude oil, WTI", 1.0),            # $/barrel
    "copper": ("Copper", 2204.62),                   # $/lb -> $/t
    "gold": ("Gold", 1.0),                           # $/troy ounce
    "cotton": ("Cotton, A Index", 0.0220462),        # US cents/lb -> $/kg
    "thermal_coal": ("Coal, South African **", 1.0), # $/t; another coal (Richards Bay), a loose check
}
CASH = {"natural_gas": "DHHNGSP", "crude_oil": "DCOILWTICO"}
NOAA_GEFS = "https://noaa-gefs-pds.s3.amazonaws.com/"


def cached(name: str, url: str) -> pathlib.Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / name
    if not f.exists():
        r = requests.get(url, timeout=300)
        r.raise_for_status()
        f.write_bytes(r.content)
    return f


def price(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA / "prices" / f"{name}.csv", index_col=0, parse_dates=True)


# ------------------------------------------------------------------ prices
def check_prices() -> pd.DataFrame:
    wb = pd.read_excel(cached("pink_sheet.xlsx", PINK_SHEET), sheet_name="Monthly Prices", header=None)
    cols = {str(v).strip(): i for i, v in wb.iloc[4].items()}
    wb = wb.iloc[6:].set_index(0)
    wb.index = pd.PeriodIndex([s.replace("M", "-") for s in wb.index], freq="M")
    series = yaml.safe_load((ROOT / "config" / "commodities.yaml").read_text())["series"]
    rows = []
    for name in series:
        df = price(name)
        c = df["close"]
        row = {
            "series": name, "first": df.index[0].date(), "last": df.index[-1].date(), "days": len(df),
            "duplicate_dates": int(df.index.duplicated().sum()),
            "weekend_dates": int((df.index.dayofweek >= 5).sum()),
            "non_positive": int((c <= 0).sum()),
        }
        if "high" in df:  # the close must lie inside the day's range
            bad = (c > df["high"] + 1e-9) | (c < df["low"] - 1e-9) | (df["high"] < df["low"])
            row["close_outside_range"] = int(bad.sum())
        if name in WORLD_BANK:
            col, k = WORLD_BANK[name]
            ours = (c.where(c > 0) * k).groupby(c.index.to_period("M")).mean()
            ours = ours[c.groupby(c.index.to_period("M")).size() >= 15]  # full months only
            theirs = pd.to_numeric(wb[cols[col]], errors="coerce")
            both = pd.concat([ours, theirs], axis=1, keys=["a", "b"]).dropna()
            ch = np.log(both).diff().dropna()
            row.update({
                "wb_months": len(both),
                "wb_corr_level": round(both["a"].corr(both["b"]), 4),
                "wb_corr_monthly_change": round(ch["a"].corr(ch["b"]), 3),
                "wb_median_ratio": round(float((both["a"] / both["b"]).median()), 3),
            })
        if name in CASH:
            cash = pd.read_csv(cached(f"fred_{CASH[name]}.csv", FRED.format(CASH[name])),
                               index_col=0, parse_dates=True).iloc[:, 0]
            cash = pd.to_numeric(cash, errors="coerce").dropna()
            both = pd.concat([c, cash], axis=1, keys=["a", "b"], sort=True).dropna()
            both = both[(both > 0).all(axis=1)]
            row.update({
                "cash_days": len(both),
                "cash_corr_level": round(both["a"].corr(both["b"]), 4),
                "cash_median_abs_gap_pct": round(float((both["a"] / both["b"] - 1).abs().median() * 100), 2),
            })
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ weather
def stations() -> pd.DataFrame:
    """GHCN stations with daily maximum and minimum temperature for at least 2010 to 2024."""
    st = pd.read_fwf(cached("ghcnd-stations.txt", GHCN + "ghcnd-stations.txt"),
                     colspecs=[(0, 11), (12, 20), (21, 30), (31, 37), (41, 71)],
                     names=["id", "lat", "lon", "elev", "name"])
    inv = pd.read_fwf(cached("ghcnd-inventory.txt", GHCN + "ghcnd-inventory.txt"),
                      colspecs=[(0, 11), (31, 35), (36, 40), (41, 45)], names=["id", "el", "y0", "y1"])
    ok = inv[(inv.y0 <= 2010) & (inv.y1 >= 2024) & inv.el.isin(["TMAX", "TMIN"])]
    n = ok.groupby("id").el.nunique()
    return st[st.id.isin(n[n == 2].index)]


def station_daily(sid: str) -> pd.DataFrame:
    df = pd.read_csv(cached(f"ghcn_{sid}.csv", GHCN + f"csv/by_station/{sid}.csv"), dtype={"Q_FLAG": str},
                     usecols=["DATE", "ELEMENT", "DATA_VALUE", "Q_FLAG"])
    df = df[df.Q_FLAG.isna() & df.ELEMENT.isin(["TMAX", "TMIN", "PRCP"])]  # drop values NOAA flags as suspect
    df["date"] = pd.to_datetime(df.DATE.astype(str), format="%Y%m%d")
    return df.pivot(index="date", columns="ELEMENT", values="DATA_VALUE") / 10.0  # tenths of deg C and of mm


def anomaly(s: pd.Series) -> pd.Series:
    """Remove the average for each month of the year, so the seasons cannot inflate a correlation."""
    return s - s.groupby(s.index.month).transform("mean")


def check_weather(max_km: float = 100.0, min_days: int = 2000) -> pd.DataFrame:
    st = stations()
    rows = []
    for f in sorted((DATA / "weather_actual" / "points").glob("*.csv")):
        lat, lon = (float(v) for v in f.stem.split("_"))
        era = pd.read_csv(f, index_col=0, parse_dates=True)
        full = era.dropna()
        row = {
            "lat": lat, "lon": lon, "first": era.index[0].date(), "last": era.index[-1].date(),
            "days": len(era), "calendar_gaps": int((era.index.to_series().diff().dt.days > 1).sum()),
            "missing_values": int(era.iloc[:-1].isna().any(axis=1).sum()),  # the newest day may be partial
            "tmin_above_tmax": int((full.temperature_2m_min > full.temperature_2m_max).sum()),
            "negative_rain": int((era.precipitation_sum < 0).sum()),
        }
        km = 6371 * 2 * np.arcsin(np.sqrt(
            np.sin(np.radians(st.lat - lat) / 2) ** 2
            + np.cos(np.radians(lat)) * np.cos(np.radians(st.lat)) * np.sin(np.radians(st.lon - lon) / 2) ** 2))
        # nearest station within max_km that has enough days in common (try the four nearest)
        for sid in km[km <= max_km].nsmallest(4).index:
            s = st.loc[sid]
            obs = station_daily(s.id)
            both = era.join(obs, how="inner")
            both = both[both.index >= "2000-01-01"]
            if not {"TMAX", "TMIN"} <= set(both.columns):
                continue
            t = both.dropna(subset=["TMAX", "TMIN", "temperature_2m_max", "temperature_2m_min"])
            if len(t) < min_days:
                continue
            row.update({
                "station": s.id, "station_name": s["name"], "km": round(float(km[sid])),
                "station_elevation_m": s.elev,
                "station_days": len(t),
                "tmax_corr": round(t.temperature_2m_max.corr(t.TMAX), 3),
                "tmin_corr": round(t.temperature_2m_min.corr(t.TMIN), 3),
                "tmax_anom_corr": round(anomaly(t.temperature_2m_max).corr(anomaly(t.TMAX)), 3),
                "tmin_anom_corr": round(anomaly(t.temperature_2m_min).corr(anomaly(t.TMIN)), 3),
                "tmax_bias": round(float((t.temperature_2m_max - t.TMAX).mean()), 2),
                "tmin_bias": round(float((t.temperature_2m_min - t.TMIN).mean()), 2),
            })
            if "PRCP" in both:
                p = both.dropna(subset=["PRCP", "precipitation_sum"])
                m = p[["precipitation_sum", "PRCP"]].groupby(p.index.to_period("M")).agg(["sum", "size"])
                m = m[m[("PRCP", "size")] >= 25]  # months with nearly every day reported
                if len(m) >= 24:
                    a, b = m[("precipitation_sum", "sum")], m[("PRCP", "sum")]
                    row.update({"rain_months": len(m), "rain_monthly_corr": round(a.corr(b), 3),
                                "rain_ratio": round(float(a.sum() / b.sum()), 2)})
            break
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ forecasts
def check_forecasts() -> tuple[pd.DataFrame, pd.DataFrame]:
    comp, skill = [], []
    for f in sorted((DATA / "forecasts_recent" / "points").glob("*.csv")):
        fc = pd.read_csv(f, parse_dates=["init_date", "valid_date"])
        runs = pd.DatetimeIndex(sorted(fc.init_date.unique()))
        comp.append({
            "point": f.stem, "first_run": runs[0].date(), "last_run": runs[-1].date(), "runs": len(runs),
            "missing_runs": len(pd.date_range(runs[0], runs[-1])) - len(runs),
            "runs_without_10_days": int((fc.groupby("init_date").day_ahead.nunique() != 10).sum()),
            "missing_values": int(fc.isna().any(axis=1).sum()),
            "negative_rain": int((fc[["rain_ctrl", "rain_mean"]] < -1e-9).any(axis=1).sum()),
            "valid_date_wrong": int((fc.valid_date != fc.init_date + pd.to_timedelta(fc.day_ahead, unit="D")).sum()),
        })
        era = pd.read_csv(DATA / "weather_actual" / "points" / f.name, index_col=0, parse_dates=True)
        j = fc.join(era[["temperature_2m_mean", "precipitation_sum"]], on="valid_date").dropna()
        j["point"] = f.stem
        skill.append(j)
    j = pd.concat(skill)
    # remove each point's average gap between model and reanalysis, then pool the points
    j["err_ctrl"] = j.tmean_ctrl - j.temperature_2m_mean
    j["err_mean"] = j.tmean_mean - j.temperature_2m_mean
    for c in ("err_ctrl", "err_mean"):
        j[c] -= j.groupby("point")[c].transform("mean")
    rows = []
    for d, g in j.groupby("day_ahead"):
        rows.append({
            "day_ahead": d, "pairs": len(g),
            "temp_rmse_control": round(float(np.sqrt((g.err_ctrl ** 2).mean())), 2),
            "temp_rmse_31_run_average": round(float(np.sqrt((g.err_mean ** 2).mean())), 2),
            "temp_spread": round(float(g.tmean_sd.mean()), 2),
            "temp_corr_control": round(g.tmean_ctrl.corr(g.temperature_2m_mean), 4),
            "rain_ratio_control_to_era5": round(float(g.rain_ctrl.sum() / g.precipitation_sum.sum()), 2),
        })
    return pd.DataFrame(comp), pd.DataFrame(rows)


def check_noaa_files(runs=("2021-02-08", "2025-01-27", "2026-12-22"),
                     points=((40.71, -74.01), (42.0, -93.5), (-21.5, -45.5), (6.7, -1.6))) -> pd.DataFrame:
    """Recompute day-0 control-run temperature from NOAA's own GRIB files and compare with our archive.

    Our forecasts come through dynamical.org's copy. This reads the same runs from NOAA's
    public store, one 2 m temperature field per 3-hour step, and averages hours 3 to 24.
    """
    import eccodes

    def field(run: str, hour: int):
        u = f"{NOAA_GEFS}gefs.{run.replace('-', '')}/00/atmos/pgrb2sp25/gec00.t00z.pgrb2s.0p25.f{hour:03d}"
        idx = requests.get(u + ".idx", timeout=60).text.splitlines()
        i = next(i for i, line in enumerate(idx) if "TMP:2 m above ground" in line)
        a, b = int(idx[i].split(":")[1]), int(idx[i + 1].split(":")[1]) - 1
        h = eccodes.codes_new_from_message(requests.get(u, headers={"Range": f"bytes={a}-{b}"}, timeout=120).content)
        grid = eccodes.codes_get_values(h).reshape(eccodes.codes_get(h, "Nj"), eccodes.codes_get(h, "Ni"))
        lat0 = eccodes.codes_get(h, "latitudeOfFirstGridPointInDegrees")
        lon0 = eccodes.codes_get(h, "longitudeOfFirstGridPointInDegrees")
        eccodes.codes_release(h)
        return grid, lat0, lon0

    rows = []
    for run in runs:
        acc = {p: [] for p in points}
        for hour in range(3, 27, 3):
            grid, lat0, lon0 = field(run, hour)
            for lat, lon in points:
                acc[(lat, lon)].append(grid[round((lat0 - lat) / 0.25), round(((lon - lon0) % 360) / 0.25)] - 273.15)
        for lat, lon in points:
            fc = pd.read_csv(DATA / "forecasts_recent" / "points" / f"{lat:+.2f}_{lon:+.2f}.csv")
            ours = fc[(fc.init_date == run) & (fc.day_ahead == 0)].tmean_ctrl.iloc[0]
            rows.append({"run": run, "lat": lat, "lon": lon, "noaa_file": round(float(np.mean(acc[(lat, lon)])), 3),
                         "ours": ours, "gap": round(float(ours - np.mean(acc[(lat, lon)])), 3)})
    return pd.DataFrame(rows)


def main() -> None:
    what = sys.argv[1:] or ["prices", "weather", "forecasts"]
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 250, "display.max_columns", 40)
    if "prices" in what:
        t = check_prices()
        t.to_csv(RESULTS / "validation_prices.csv", index=False)
        print(t.to_string(index=False))
    if "weather" in what:
        t = check_weather()
        t.to_csv(RESULTS / "validation_weather.csv", index=False)
        print(t.to_string(index=False))
    if "forecasts" in what:
        comp, skill = check_forecasts()
        comp.to_csv(RESULTS / "validation_forecast_archive.csv", index=False)
        skill.to_csv(RESULTS / "validation_forecast_error.csv", index=False)
        print(comp.drop(columns="point").describe().loc[["min", "max"]].to_string())
        print(skill.to_string(index=False))
    if "noaa" in what:  # not run by default: needs eccodes and about 100 MB of downloads
        t = check_noaa_files()
        t.to_csv(RESULTS / "validation_forecast_source.csv", index=False)
        print(t.to_string(index=False))


if __name__ == "__main__":
    main()
