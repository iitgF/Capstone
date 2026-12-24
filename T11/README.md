# T11, Phase II (DA 488)

Not started, apart from the data download. Planned scope:

- Onions (Lasalgaon) and tomatoes (Kolar), daily cash prices.
- Seven Chinese futures: iron ore, coking coal, steel rebar, PVC, eggs, palm oil, and apples (Zhengzhou, added 22 December 2026, history from 22 December 2017).
- Wool is asked for but has no free daily price yet: see the root README.
- Timing rule: always the previous day's forecast, because these prices are
  set before or just as the midnight UTC forecast arrives.
- Questions: does weather help predict onion and tomato prices, and do
  Chinese futures react as the US ones in T10 do?

## Data

Forecasts from October 2020 are in `data/forecasts_recent/` (downloaded with
`python -m t10.forecasts_recent --part T11`). Actual weather and the aligned
tables are not built yet.

```
PYTHONPATH=src python -m t11.prices                                   # prices
PYTHONPATH=../T10/src python -m t10.weather_actual --part T11         # weather
```

- `data/prices/`: the six Chinese futures are downloaded. Sina's series follow
  the most traded contract and do not mark the day it changes, so switch days
  still need handling before any return is computed.
- Onions and tomatoes are not downloaded yet. The public sample key for
  data.gov.in returns ten rows per call, so a personal free key is needed
  (set `DATA_GOV_IN_KEY`).

The T11 report cites the T10 report for shared methods and does not repeat it.
