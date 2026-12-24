"""Download German day-ahead electricity prices (Energy-Charts, CC BY 4.0).

Usage:
    python -m t12.prices

Writes data/prices/electricity_hourly.csv (every auction interval, UTC) and
data/prices/electricity.csv (one row per delivery day, Europe/Berlin).

The bidding zone was DE-AT-LU until 30 September 2018 and DE-LU after. The
interval is hourly until 30 September 2025 and 15 minutes after.

Timing: the price for delivery day D is fixed at the auction at 12:00 Central
European Time on D - 1. `fixed_utc` records that moment, so weather can be
joined on what was known before it.
"""
from __future__ import annotations

import datetime as dt
import pathlib
import time

import pandas as pd
import requests

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "prices"
URL = "https://api.energy-charts.info/price"
ZONES = [("DE-AT-LU", dt.date(2015, 1, 1), dt.date(2018, 9, 30)),
         ("DE-LU", dt.date(2018, 10, 1), None)]


def fetch(zone: str, start: dt.date, end: dt.date) -> pd.Series:
    parts = []
    year = start.year
    while year <= end.year:  # one request per year
        a = max(start, dt.date(year, 1, 1))
        b = min(end, dt.date(year, 12, 31))
        for attempt in range(4):
            r = requests.get(URL, params={"bzn": zone, "start": a.isoformat(), "end": b.isoformat()}, timeout=120)
            if r.status_code == 200:
                break
            time.sleep(10 * (attempt + 1))
        else:
            raise RuntimeError(f"Energy-Charts refused {zone} {year}: {r.status_code}")
        j = r.json()
        parts.append(pd.Series(j["price"], index=pd.to_datetime(j["unix_seconds"], unit="s", utc=True)))
        year += 1
        time.sleep(1)
    return pd.concat(parts).dropna()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    today = dt.date.today()
    frames = []
    for zone, a, b in ZONES:
        s = fetch(zone, a, b or today)
        frames.append(pd.DataFrame({"eur_mwh": s, "zone": zone}))
    hourly = pd.concat(frames)
    hourly = hourly[~hourly.index.duplicated(keep="last")].sort_index()
    hourly.index.name = "time_utc"
    hourly.to_csv(OUT / "electricity_hourly.csv")

    local = hourly.tz_convert("Europe/Berlin")
    day = local.index.normalize().tz_localize(None)
    daily = local.groupby(day)["eur_mwh"].agg(mean="mean", min="min", max="max", intervals="size")
    daily["negative_intervals"] = (local["eur_mwh"] < 0).groupby(day).sum()
    daily["zone"] = local.groupby(day)["zone"].first()
    noon_before = (daily.index - pd.Timedelta(days=1) + pd.Timedelta(hours=12)).tz_localize("Europe/Berlin")
    daily["fixed_utc"] = noon_before.tz_convert("UTC").tz_localize(None)
    daily.index.name = "delivery_date"
    daily.to_csv(OUT / "electricity.csv", float_format="%.6g")
    full = pd.date_range(daily.index[0], daily.index[-1])
    print("days", len(daily), daily.index[0].date(), daily.index[-1].date(),
          "missing days", len(full) - len(daily),
          "days with negative mean", int((daily["mean"] < 0).sum()))


if __name__ == "__main__":
    main()
