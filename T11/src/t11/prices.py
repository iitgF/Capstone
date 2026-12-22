"""Download daily prices for the T11 series.

Usage:
    python -m t11.prices

Six Chinese futures come from Sina Finance (main-contract series, which follow
the most traded contract and do not mark the switch day). Onions and tomatoes
come from India's open data portal, which republishes Agmarknet.

Set DATA_GOV_IN_KEY to your own free key from data.gov.in. Without a key the
Indian series are skipped. Files downloaded by hand can be used instead:

    python -m t11.prices --india-csv-dir path/to/folder

where the folder holds the CSV exports for each market name.

Writes one CSV per series to data/prices/.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import pathlib
import re
import subprocess

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "prices"

SINA = {
    "iron_ore": "I0", "coking_coal": "JM0", "steel_rebar": "RB0",
    "pvc": "V0", "eggs": "JD0", "palm_oil": "P0",
    "apples": "AP0",  # Zhengzhou apple futures, from 22 Dec 2017
}
# Market names changed over time, so each series joins several names.
INDIA = {
    "onions": {"State": "Maharashtra", "Commodity": "Onion",
               "Markets": ["Lasalgaon", "Lasalgaon APMC", "APMC Lasalgaon "]},
    "tomatoes": {"State": "Karnataka", "Commodity": "Tomato",
                 "Markets": ["Kolar", "Kolar APMC"]},
}
RESOURCE = "https://api.data.gov.in/resource/35985678-0d79-46b4-9ed6-6f13308a1d24"


def curl(args: list[str]) -> str:
    # curl is used because Python's requests timed out against data.gov.in
    return subprocess.run(["curl", "-sS", "-m", "120", *args], capture_output=True, text=True, check=True).stdout


def sina(symbol: str) -> pd.DataFrame:
    url = ("https://stock2.finance.sina.com.cn/futures/api/jsonp.php/"
           f"var%20_{symbol}=/InnerFuturesNewService.getDailyKLine?symbol={symbol}")
    m = re.search(r"\((\[.*\])\)", curl([url]), re.S)
    if not m:
        raise RuntimeError(f"Sina returned no data for {symbol}")
    df = pd.DataFrame(json.loads(m[1])).rename(
        columns={"d": "date", "o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"})
    df["date"] = pd.to_datetime(df["date"])
    cols = ["open", "high", "low", "close", "volume"]
    df[cols] = df[cols].apply(pd.to_numeric, errors="coerce")
    return df.set_index("date")[cols].sort_index()


def india_from_files(spec: dict, folder: pathlib.Path) -> pd.DataFrame:
    parts = []
    for f in sorted(folder.glob("*.csv")):
        page = pd.read_csv(f)
        if len(page):
            parts.append(page)
    raw = pd.concat(parts)
    raw = raw[(raw["Commodity"] == spec["Commodity"]) & raw["Market"].isin(spec["Markets"])]
    return _india_daily(raw)


def india(spec: dict) -> pd.DataFrame:
    key = os.environ["DATA_GOV_IN_KEY"]
    parts = []
    for market in spec["Markets"]:
        offset = 0
        while True:
            text = curl(["-G", RESOURCE, "-d", f"api-key={key}", "-d", "format=csv",
                         "-d", "limit=10000", "-d", f"offset={offset}",
                         "--data-urlencode", f"filters[State]={spec['State']}",
                         "--data-urlencode", f"filters[Commodity]={spec['Commodity']}",
                         "--data-urlencode", f"filters[Market]={market}"])
            page = pd.read_csv(io.StringIO(text)) if text.strip() else pd.DataFrame()
            if page.empty:
                break
            parts.append(page)
            if len(page) < 10000:
                break
            offset += 10000
    return _india_daily(pd.concat(parts))


def _india_daily(raw: pd.DataFrame) -> pd.DataFrame:
    raw = raw.drop_duplicates().copy()
    raw["date"] = pd.to_datetime(raw["Arrival_Date"], dayfirst=True)
    for c in ("Modal_Price", "Min_Price", "Max_Price"):
        raw[c] = pd.to_numeric(raw[c], errors="coerce")
    # Several varieties can be listed on one day: take the median across them.
    g = raw.groupby("date")
    out = pd.DataFrame({
        "close": g["Modal_Price"].median(),   # rupees per quintal
        "min": g["Min_Price"].median(),
        "max": g["Max_Price"].median(),
        "varieties": g["Variety"].nunique(),
    })
    return out.sort_index()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--india-csv-dir", type=pathlib.Path)
    ap.add_argument("--skip-sina", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, symbol in ({} if args.skip_sina else SINA).items():
        df = sina(symbol)
        df.to_csv(OUT / f"{name}.csv")
        print(name, len(df), df.index[0].date(), df.index[-1].date())
    for name, spec in INDIA.items():
        if args.india_csv_dir:
            df = india_from_files(spec, args.india_csv_dir)
        elif os.environ.get("DATA_GOV_IN_KEY"):
            df = india(spec)
        else:
            print(f"skipped {name}: set DATA_GOV_IN_KEY or pass --india-csv-dir")
            continue
        df.to_csv(OUT / f"{name}.csv")
        print(name, len(df), df.index[0].date(), df.index[-1].date())


if __name__ == "__main__":
    main()
