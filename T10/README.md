# T10, Phase I (DA 487)

**Question.** How much does each US and European commodity price move on the
day the weather forecast changes, and does storage explain the differences?

**Timing rule.** T10 prices settle in the US or European afternoon, 10 hours
or more after NOAA's midnight UTC forecast is complete (about 05:30 UTC). The
change from yesterday's close to today's close therefore brackets the forecast
news, and the same day's forecast is safe to use.

## Series

Finish these first: coffee, cocoa, wheat, corn, soybeans, natural gas, crude
oil, copper, gold (placebo) and pork belly, with lean hog futures beside pork
belly. Add cotton, thermal coal, milk and palladium only if time allows.
Details are in [config/commodities.yaml](config/commodities.yaml).

## Run

```
pip install -r requirements.txt
PYTHONPATH=src python -m t10.prices        # first ten, to data/prices/
PYTHONPATH=src python -m t10.prices --all  # all T10 series
PYTHONPATH=src python -m t10.rolls         # check the contract switch days
PYTHONPATH=src python -m t10.weather_actual  # actual weather, slow (rate limits)
PYTHONPATH=src python -m t10.forecasts_recent  # forecasts from October 2020
PYTHONPATH=src python -m t10.align         # data/aligned/<series>.csv
```

## Status

| Step | State |
|---|---|
| 1. Literature and test protocol | Reaction test rules fixed in `docs/protocol.md` before running. Prediction test rules and storage score not written |
| 2. Daily price data | All 15 series downloaded (22 Dec 2026). Contract switch days marked and confirmed for 9 of 11 rules. Cleaning rules for pork belly not yet written |
| 3. Weather data | Actual weather (ERA5) and forecasts from October 2020 downloaded for the first ten. Aligned tables in `data/aligned/`. Forecasts for 2000 to 2019 not started. Regions not yet checked against production statistics |
| 4. Models | Not started |
| 5. Tests | Reaction test run (`python -m t10.react`, results in `results/`). No series passes the pre-set rule; natural gas misses it narrowly (p = 0.0114 against 0.0111). Prediction test not started |
| 6. Storage comparison | Score drafted in `docs/storage_score.md` (weeks of use in stock); five figures still to check; not yet compared with reactions |
| 7. Report | Draft in `report/report.tex`: title, introduction, problem, data and method written; reaction results written; prediction results, storage comparison, discussion and conclusion marked TO COME |
| 8. Video and repository | Not started |

## Data files

| Folder | What it holds |
|---|---|
| `data/prices/` | One file per series, as downloaded |
| `data/weather_actual/` | ERA5 daily weather per region from 2000, with the date each value became available. `points/` holds the single grid points |
| `data/forecasts_recent/` | GEFS 00 UTC forecasts per region from 1 October 2020: one row per run and day ahead (0 to 9), control run, 31-run average and spread |
| `data/aligned/` | One table per series, one row per trading day: price, clean returns, same-day weather (`wx_`), latest published weather (`wxk_`) and that day's forecast (`fc_`). Column meanings are at the top of `src/t10/align.py` |

Forecast check (22 Dec 2026): against ERA5, the day-0 forecast temperature
correlates 0.91 to 1.00 and the day-9 forecast 0.84 to 0.96 across four
regions. Forecast rain in West Africa averages 1.3 to 1.65 times ERA5, so
forecasts must be compared with past forecasts, not with ERA5.

## Known data issues (22 Dec 2026)

- **Cocoa (CC=F):** Yahoo often returns a single day for this symbol. The
  downloader tries both Yahoo hosts several times, refuses short results and
  keeps the earlier file, so a failed run does no harm. Rerun later.
- **Crude oil:** one negative settlement (20 April 2020). Percentage changes
  are undefined around it, so that day needs a stated rule.
- **Pork belly:** one non-positive value and 25 daily moves above 20%. Needs a
  cleaning rule fixed before modelling.
- **Volume:** wheat and lean hogs show zero volume on 17% and 13% of days,
  mostly in early years. Check before using data from before about 2007.
- **Contract switches:** Yahoo joins front contracts without marking the
  switch day. `t10.rolls` works the days out from each exchange's expiry rule
  and sets the return on those days to missing. Always take returns from
  `rolls.clean_returns`, never from the raw price.

## Contract switch check (22 Dec 2026)

`python -m t10.rolls` compares the average absolute price change on each
marked switch day with an ordinary day (1.0). A clear peak on the switch day
and none on its neighbours means the rule found the right day.

| Series | Day before | Switch day | Day after | Verdict |
|---|---|---|---|---|
| Lean hogs | 0.50 | 5.77 | 1.03 | Rule confirmed |
| Corn | 1.07 | 2.76 | 0.98 | Rule confirmed |
| Soybeans | 1.24 | 2.20 | 0.99 | Rule confirmed |
| Wheat | 0.90 | 1.85 | 0.89 | Rule confirmed |
| Natural gas | 1.18 | 1.83 | 0.95 | Rule confirmed |
| Coffee | 1.13 | 1.56 | 1.03 | Rule confirmed |
| Crude oil | 0.92 | 1.31 | 1.00 | Rule confirmed, small jump |
| Copper | 0.99 | 1.00 | 1.05 | No peak. Not confirmed |
| Gold | 0.89 | 0.95 | 1.07 | No peak. Not confirmed |
| Cotton | 1.13 | 2.33 | 0.98 | Rule confirmed |
| Cocoa | 1.14 | 1.72 | 1.08 | Rule confirmed |

For copper and gold the gap between neighbouring contracts is small compared
with a normal day's move, so this check cannot tell whether the rule is right.
Their switch jumps are also too small to matter much, but the rule should be
confirmed against the exchange's documents in step 1.

## Report

The T10 report is self-contained and opens with why the 23 commodities are
split into three parts. The T11 and T12 reports do not repeat it: they cite
the earlier report for shared methods and data.
