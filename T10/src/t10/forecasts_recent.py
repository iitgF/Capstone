"""Download archived NOAA GEFS forecasts (1 October 2020 onwards) for the T10 regions.

Usage:
    python -m t10.forecasts_recent                  # every region
    python -m t10.forecasts_recent --only corn
    python -m t10.forecasts_recent --part T12       # regions of another part

Source: dynamical.org's copy of the operational GEFS 00 UTC runs (CC BY 4.0),
read straight from Amazon S3, no account. Only the grid points in
config/regions.yaml are read.

For every 00 UTC run and every point, the output has one row per day ahead:

    init_date    the date of the 00 UTC run
    day_ahead    0 to 9. Day 0 is the run's own UTC date (hours 3 to 24)
    valid_date   init_date + day_ahead
    tmean_ctrl, tmean_mean, tmean_sd   2 m temperature, deg C: the control run,
                 the average of the 31 runs, and their spread
    rain_ctrl, rain_mean, rain_sd      precipitation, mm per day, likewise

A 00 UTC run is complete to day 10 at about 05:30 UTC. Region files carry
`available_utc` = init_date 05:45 UTC: later code must only use a forecast for
prices fixed after that time.

Points are cached in data/forecasts_recent/points/, so a rerun continues where
it stopped. One point takes a few minutes.
"""
from __future__ import annotations

import argparse
import pathlib
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
BUCKET = "dynamical-noaa-gefs"
PREFIX = "noaa-gefs-forecast-35-day/v0.2.0.icechunk/"
DAYS = 10
STEPS_PER_DAY = 8  # 3-hourly steps
BATCH = 16         # runs read per request
THREADS = 12


def open_store():
    import icechunk
    import xarray as xr

    st = icechunk.s3_storage(bucket=BUCKET, prefix=PREFIX, region="us-west-2", anonymous=True)
    store = icechunk.Repository.open(st).readonly_session("main").store
    return xr.open_zarr(store, consolidated=False, chunks=None)


def daily(block: np.ndarray) -> np.ndarray:
    """(runs, members, 80 steps) -> (runs, members, 10 days), mean over each day."""
    r, m, _ = block.shape
    return np.nanmean(block.reshape(r, m, DAYS, STEPS_PER_DAY), axis=3)


def read_batch(ds, lat: float, lon: float, sl: slice) -> pd.DataFrame:
    sub = ds[["temperature_2m", "precipitation_surface"]].sel(
        latitude=lat, longitude=lon, method="nearest"
    ).isel(init_time=sl, lead_time=slice(1, DAYS * STEPS_PER_DAY + 1))
    for attempt in range(4):
        try:
            sub = sub.load()
            break
        except Exception:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))
    temp = daily(sub["temperature_2m"].values)                    # deg C
    rain = daily(sub["precipitation_surface"].values) * 86400.0   # kg/m2/s -> mm/day
    inits = pd.to_datetime(sub["init_time"].values)
    rows = []
    for i, init in enumerate(inits):
        for d in range(DAYS):
            rows.append((
                init, d, init + pd.Timedelta(days=d),
                temp[i, 0, d], np.nanmean(temp[i, :, d]), np.nanstd(temp[i, :, d]),
                rain[i, 0, d], np.nanmean(rain[i, :, d]), np.nanstd(rain[i, :, d]),
            ))
    return pd.DataFrame(rows, columns=[
        "init_date", "day_ahead", "valid_date",
        "tmean_ctrl", "tmean_mean", "tmean_sd", "rain_ctrl", "rain_mean", "rain_sd",
    ])


def fetch_point(ds, lat: float, lon: float, cache: pathlib.Path, max_runs: int | None = None) -> pd.DataFrame:
    f = cache / f"{lat:+.2f}_{lon:+.2f}.csv"
    if f.exists():
        return pd.read_csv(f, parse_dates=["init_date", "valid_date"])
    n = ds.sizes["init_time"] if max_runs is None else min(max_runs, ds.sizes["init_time"])
    slices = [slice(a, min(a + BATCH, n)) for a in range(0, n, BATCH)]
    with ThreadPoolExecutor(THREADS) as pool:
        parts = list(pool.map(lambda sl: read_batch(ds, lat, lon, sl), slices))
    df = pd.concat(parts).sort_values(["init_date", "day_ahead"])
    if max_runs is None:  # only cache complete downloads
        cache.mkdir(parents=True, exist_ok=True)
        df.to_csv(f, index=False, float_format="%.4g")
    return df


def region_frame(ds, points: list[dict], cache: pathlib.Path) -> pd.DataFrame:
    total = sum(p["w"] for p in points)
    acc = None
    for p in points:
        df = fetch_point(ds, p["lat"], p["lon"], cache).set_index(["init_date", "day_ahead", "valid_date"])
        df = df * (p["w"] / total)
        acc = df if acc is None else acc.add(df)
    # Note: the weighted average of point spreads is a rough guide only, not
    # the spread of the regional average.
    acc = acc.reset_index()
    acc["available_utc"] = acc["init_date"] + pd.Timedelta(hours=5, minutes=45)
    return acc


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--part", default="T10")
    args = ap.parse_args()
    root = ROOT.parent / args.part
    out = root / "data" / "forecasts_recent"
    cfg = yaml.safe_load((root / "config" / "regions.yaml").read_text())["regions"]
    out.mkdir(parents=True, exist_ok=True)
    ds = open_store()
    for name in args.only or cfg:
        t = time.time()
        df = region_frame(ds, cfg[name], out / "points")
        df.to_csv(out / f"{name}.csv", index=False, float_format="%.4g")
        print(name, df["init_date"].min().date(), df["init_date"].max().date(),
              "runs", df["init_date"].nunique(), "missing", int(df["tmean_ctrl"].isna().sum()),
              f"{time.time() - t:.0f}s", flush=True)


if __name__ == "__main__":
    main()
