# T12, Phase III (DA 489)

Not started, apart from the data download. Planned scope:

- German day-ahead electricity prices.
- Timing rule: the forecast from two days before delivery, because the auction
  closes at 12:00 Central European Time the day before delivery. The auction
  day's own forecast is a second, tighter version to test.
- Simulated purchasing decisions for a food business.
- A live early-warning dashboard, and forecast uncertainty if time allows.

## Data

Forecasts from October 2020 are in `data/forecasts_recent/` (downloaded with
`python -m t10.forecasts_recent --part T12`). Actual weather and the aligned
tables are not built yet.

```
PYTHONPATH=src python -m t12.prices                                   # prices
PYTHONPATH=../T10/src python -m t10.weather_actual --part T12         # weather
```

- `data/prices/electricity.csv`: one row per delivery day from 1 January 2015,
  with the mean, minimum and maximum price, the number of auction intervals,
  the bidding zone, and `fixed_utc`, the moment the price was set.
- `data/prices/electricity_hourly.csv`: every auction interval.
- Prices can be zero or negative, so percentage changes are not defined. Model
  the price level or its change in euros.

The T12 report cites the T10 and T11 reports for shared methods and does not
repeat them.
