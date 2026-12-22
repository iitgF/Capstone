"""Download daily prices for the T10 series.

Usage:
    python -m t10.prices                 # the first ten (plus lean hogs)
    python -m t10.prices --all           # all T10 series
    python -m t10.prices --only corn gold

Writes one CSV per series to T10/data/prices/ and a dated summary to
T10/data/prices/_summary.csv. Data is not committed to the repository.

Yahoo's "=F" series join successive front contracts and do not say when the
contract switches. This module only downloads. Switch days are handled in
t10.rolls (to be written), which must run before any return is computed.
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
CONFIG = ROOT / "config" / "commodities.yaml"
OUT = ROOT / "data" / "prices"
START = dt.date(2000, 1, 1)
MIN_ROWS = 250  # a source that returns less than a year is treated as broken
UA = {"User-Agent": "Mozilla/5.0"}  # Yahoo refuses the default client name


def load_config() -> dict:
    return yaml.safe_load(CONFIG.read_text())


def _get(url: str, params: dict, tries: int = 4) -> requests.Response:
    for i in range(tries):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=60)
            if r.status_code == 200:
                return r
        except requests.RequestException:
            pass
        time.sleep(2 ** (i + 1))
    raise RuntimeError(f"download failed after {tries} tries: {url}")


def yahoo(symbol: str, start: dt.date = START) -> pd.DataFrame:
    """Daily bars for one Yahoo symbol. The date is the exchange's trading date."""
    p1 = int(dt.datetime(start.year, start.month, start.day, tzinfo=dt.UTC).timestamp())
    p2 = int(dt.datetime.now(dt.UTC).timestamp())
    # Yahoo sometimes returns a single day for a symbol, and which host does so
    # changes from minute to minute. Try both hosts a few times and keep the
    # longest answer.
    res = None
    for host in ("query1", "query2") * 4:
        r = _get(
            f"https://{host}.finance.yahoo.com/v8/finance/chart/{symbol}",
            {"period1": p1, "period2": p2, "interval": "1d"},
        )
        cand = r.json()["chart"]["result"][0]
        if res is None or len(cand.get("timestamp", [])) > len(res.get("timestamp", [])):
            res = cand
        if len(res.get("timestamp", [])) >= MIN_ROWS:
            break
        time.sleep(3)
    tz = res["meta"]["exchangeTimezoneName"]
    q = res["indicators"]["quote"][0]
    df = pd.DataFrame(q, index=pd.to_datetime(res["timestamp"], unit="s", utc=True))
    df.index = df.index.tz_convert(tz).normalize().tz_localize(None)
    df.index.name = "date"
    df = df[["open", "high", "low", "close", "volume"]].dropna(subset=["close"])
    return df[~df.index.duplicated(keep="last")].sort_index()


def usda(report: int, field: str, start: dt.date = dt.date(2013, 1, 1)) -> pd.DataFrame:
    """One field of a USDA datamart report, one row per report date."""
    rows = []
    year = start.year
    this_year = dt.date.today().year
    while year <= this_year:  # one request per year keeps responses small
        q = f"report_date=01/01/{year}:12/31/{year}"
        r = _get(
            f"https://mpr.datamart.ams.usda.gov/services/v1.1/reports/{report}/"
            "Cutout and Primal Values",
            {"q": q},
        )
        rows += r.json().get("results", [])
        year += 1
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["report_date"], format="%m/%d/%Y")
    df["close"] = pd.to_numeric(df[field].astype(str).str.replace(",", ""), errors="coerce")
    df = df.dropna(subset=["close"]).drop_duplicates("date", keep="last")
    return df.set_index("date")[["close"]].sort_index()


def fetch(name: str, spec: dict) -> pd.DataFrame:
    if spec["source"] == "yahoo":
        return yahoo(spec["symbol"])
    if spec["source"] == "usda":
        return usda(spec["report"], spec["field"])
    raise ValueError(f"unknown source for {name}: {spec['source']}")


def summarise(name: str, df: pd.DataFrame) -> dict:
    ret = df["close"].pct_change()
    return {
        "series": name,
        "first": df.index[0].date(),
        "last": df.index[-1].date(),
        "days": len(df),
        "share_unchanged": round(float((ret == 0).mean()), 4),
        "share_zero_volume": (
            round(float((df["volume"] == 0).mean()), 4) if "volume" in df else None
        ),
        "non_positive_prices": int((df["close"] <= 0).sum()),
        "moves_over_20pct": int((ret.abs() > 0.20).sum()),
        "longest_gap_days": int(df.index.to_series().diff().dt.days.max()),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()

    series = load_config()["series"]
    if args.only:
        names = args.only
    else:
        names = [n for n, s in series.items() if args.all or s.get("first_ten")]

    OUT.mkdir(parents=True, exist_ok=True)
    summary = []
    failed = []
    for name in names:
        try:
            df = fetch(name, series[name])
            if len(df) < MIN_ROWS:
                raise RuntimeError(f"only {len(df)} rows returned")
        except Exception as e:  # keep any earlier good file, and carry on
            failed.append(name)
            print(f"FAILED {name}: {e}")
            continue
        df.to_csv(OUT / f"{name}.csv")
        summary.append(summarise(name, df))
        print(summary[-1])
    out = pd.DataFrame(summary)
    out["downloaded"] = dt.date.today().isoformat()
    old = OUT / "_summary.csv"
    if old.exists() and len(out):  # keep rows for series not downloaded this time
        prev = pd.read_csv(old)
        out = pd.concat([prev[~prev["series"].isin(out["series"])], out])
    if len(out):
        out.to_csv(old, index=False)
    if failed:
        raise SystemExit(f"not downloaded: {', '.join(failed)}")


if __name__ == "__main__":
    main()
