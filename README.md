# Capstone: weather and commodity prices

Honours capstone, B.Sc. (Hons) in Data Science and AI, IIT Guwahati.
Three phases of 160 hours each: DA 487 (T10), DA 488 (T11), DA 489 (T12).

## Question

Which daily commodity prices react to weather, and does storage explain the
differences? Goods that are hard to store should react more than goods held in
large global stocks. Gold is the control: weather should not matter there.

## Why the 23 commodities are split into three parts

The commodities are grouped by the time of day their prices are set. NOAA's
midnight UTC forecast is complete to 10 days ahead at about 05:30 UTC. A price
set after that can reflect the forecast. A price set before it cannot, so
matching the two by calendar date would let a model see the future.

| Part | Commodities | When the price is set | Forecast allowed |
|---|---|---|---|
| [T10](T10/) | Coffee, cocoa, cotton, wheat, corn, soybeans, natural gas, crude oil, copper, gold, palladium, milk, pork belly, thermal coal | US and European afternoon, 10 hours or more after the forecast arrives | Same day's |
| [T11](T11/) | Onions, tomatoes, and six Chinese futures: iron ore, coking coal, steel, PVC, eggs, palm oil | Chinese futures close at 07:00 UTC. Indian auctions are in the morning | Previous day's |
| [T12](T12/) | German electricity | Auction at 12:00 Central European Time the day before delivery | From two days before delivery |

The split has two benefits:

- **No hindsight.** Each part needs only one timing rule, so a forecast
  published after a price was set cannot slip in.
- **Like with like.** Futures already contain public forecasts, while cash
  prices often do not. T10 is all futures except pork belly, so differences
  between its commodities are not just differences between types of price.

The cost is a narrower storage test in T10, because the goods that are hardest
to store (onions, tomatoes, electricity) come later.

## Layout

```
T10/   Phase I:   US and European prices, same-day reaction to forecasts
T11/   Phase II:  Indian cash prices and Chinese futures
T12/   Phase III: German electricity, buyer decisions, dashboard
```

## Conventions

- Random seeds fixed at 42. Package versions pinned.
- Downloaded data is not committed. Scripts rebuild it. Terms for Yahoo
  Finance have not been checked, so publish scripts, not data.
- Every weather value carries the time it became available. Code refuses to
  join a value published after the price was set.

## AI assistance

Parts of this repository were written with Claude (Anthropic). All design
decisions were made by the author.

## Reports

There are three reports, one per part. Each later report builds on the
earlier ones and cites them, without repeating their content.
