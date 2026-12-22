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
```

## Status

| Step | State |
|---|---|
| 1. Literature and test protocol | Not started. Settlement times marked `confirmed: false` in the config must be checked |
| 2. Daily price data | Download works for 10 of 11 series (22 Dec 2026). Contract switches not yet handled |
| 3. Weather data | Not started |
| 4. Models | Not started |
| 5. Tests | Not started |
| 6. Storage comparison | Not started |
| 7. Report | Not started |
| 8. Video and repository | Not started |

## Known data issues (22 Dec 2026)

- **Cocoa (CC=F):** Yahoo returned a single day on 22 Dec 2026, although the
  full history downloaded earlier the same day. The downloader refuses short
  results and keeps any earlier file. Retry, and keep a dated private copy of
  every series once it downloads.
- **Crude oil:** one negative settlement (20 April 2020). Percentage changes
  are undefined around it, so that day needs a stated rule.
- **Pork belly:** one non-positive value and 25 daily moves above 20%. Needs a
  cleaning rule fixed before modelling.
- **Volume:** wheat and lean hogs show zero volume on 17% and 13% of days,
  mostly in early years. Check before using data from before about 2007.
- **Contract switches:** Yahoo joins front contracts without marking the
  switch day. No return may be computed until these days are handled.

## Report

The T10 report is self-contained and opens with why the 23 commodities are
split into three parts. The T11 and T12 reports do not repeat it: they cite
the earlier report for shared methods and data.
