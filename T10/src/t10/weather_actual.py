"""Download actual daily weather (ERA5, through Open-Meteo) for the T10 regions.

Usage:
    python -m t10.weather_actual                 # every region
    python -m t10.weather_actual --only corn natural_gas
    python -m t10.weather_actual --part T12      # regions of another part

One CSV per grid point is cached in data/weather_actual/points/, so a rerun
only fetches what is missing. One CSV per region (weighted average of its
points) goes to data/weather_actual/.

Rules built in:
- `models=era5` is always passed. Open-Meteo's default mixes in other models.
- Days are UTC days, to line up with the 00 UTC forecast runs.
- ERA5 arrives about five days late. Every row carries `available`, the first
  UTC date on which that day's value could have been used: date + 6 days.
  Later code must join on `available`, never on `date`.

Open-Meteo's free service limits use per minute, hour and day, and a long
history counts as many calls. Expect roughly 14 points an hour from 2000.
"""
from __future__ import annotations

import argparse
import datetime as dt
import pathlib
import time

import pandas as pd
import requests
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
REGIONS = ROOT / "config" / "regions.yaml"
OUT = ROOT / "data" / "weather_actual"
CACHE = OUT / "points"
START = "2000-01-01"
DELAY_DAYS = 6
VARS = [
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "wind_speed_10m_max",
]
URL = "https://archive-api.open-meteo.com/v1/archive"


def point_file(lat: float, lon: float) -> pathlib.Path:
    return CACHE / f"{lat:+.2f}_{lon:+.2f}.csv"


def fetch_point(lat: float, lon: float, pause: float = 65.0) -> pd.DataFrame:
    f = point_file(lat, lon)
    if f.exists():
        return pd.read_csv(f, index_col=0, parse_dates=True)
    end = (dt.datetime.now(dt.UTC).date() - dt.timedelta(days=DELAY_DAYS)).isoformat()
    params = {
        "latitude": lat, "longitude": lon, "start_date": START, "end_date": end,
        "daily": ",".join(VARS), "models": "era5", "timezone": "UTC",
    }
    last = ""
    for attempt in range(6):
        try:
            r = requests.get(URL, params=params, timeout=180)
            if r.status_code == 200:
                break
            last = f"{r.status_code} {r.text[:200]}"
        except requests.RequestException as e:  # timeouts happen on long histories
            last = repr(e)[:200]
        time.sleep(pause * (attempt + 1))  # 429 means a rate limit: wait and retry
    else:
        raise RuntimeError(f"Open-Meteo failed for {lat},{lon}: {last}")
    d = r.json()["daily"]
    df = pd.DataFrame(d).set_index("time")
    df.index = pd.to_datetime(df.index)
    df.index.name = "date"
    f.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(f)
    time.sleep(pause)  # stay under the per-minute limit
    return df


def region_frame(points: list[dict]) -> pd.DataFrame:
    total = sum(p["w"] for p in points)
    acc = None
    for p in points:
        df = fetch_point(p["lat"], p["lon"]) * (p["w"] / total)
        acc = df if acc is None else acc.add(df)
    acc["available"] = acc.index + pd.Timedelta(days=DELAY_DAYS)
    return acc


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--part", default="T10", help="T10, T11 or T12: whose regions to download")
    args = ap.parse_args()
    global CACHE
    root = ROOT.parent / args.part
    out = root / "data" / "weather_actual"
    CACHE = out / "points"
    cfg = yaml.safe_load((root / "config" / "regions.yaml").read_text())["regions"]
    out.mkdir(parents=True, exist_ok=True)
    for name in args.only or cfg:
        df = region_frame(cfg[name])
        df.to_csv(out / f"{name}.csv")
        print(name, df.index[0].date(), df.index[-1].date(), len(df),
              "missing:", int(df[VARS].isna().any(axis=1).sum()))


if __name__ == "__main__":
    main()
