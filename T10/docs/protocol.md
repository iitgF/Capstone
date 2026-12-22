# T10 test rules, fixed before any result

Written and committed on 22 December 2026, before the reaction test was run
on any series. Anything changed later is listed at the bottom with its date.

## What had already been seen

One number. While checking that the aligned tables were built correctly, the
correlation between the daily natural gas return and the temperature forecast
revision in winter was printed: -0.127 with the control run, -0.162 with the
31-run average (623 days). No other series was looked at. Natural gas is
therefore not a clean test, and the report says so.

## Sample

Every trading day from 1 October 2020 to 22 December 2026 that has a return
and a forecast revision. Days on which the futures series switches contract
have no return and drop out. The reaction test explains a return with news
released the same morning. It predicts nothing, so there is no training and
test split. The split belongs to the prediction test, written up separately.

## The main test (one per commodity)

    return(t) = a + b1 * temperature revision(t) + b2 * rain revision(t)
                  + c * return(t-1) + error

- return(t): log return from the previous settlement to settlement on day t.
- revisions: change in the control run's forecast since the previous trading
  day's run, averaged over the days both runs cover (columns
  `fc_tmean_rev`, `fc_rain_rev`), each divided by its standard deviation in
  the sample, so b is the return per one standard deviation of news.
- The test: b1 = b2 = 0 jointly (Wald test, Newey-West errors, 5 lags).
  One p-value per commodity. No sign is assumed.
- Size of the effect: the gain in R squared from adding the two revisions.

Days used, fixed here from what is generally known about each market:

| Series | Months | Reason |
|---|---|---|
| Natural gas | Nov to Mar | heating demand |
| Gold (placebo) | Nov to Mar | same weather and months as natural gas |
| Corn | Jun to Aug | pollination and grain fill |
| Wheat | Apr to Jun | heading and grain fill of hard red winter wheat |
| Soybeans | all year | region mixes Brazil and the US |
| Coffee | May to Sep | Brazilian frost and dry season |
| Cocoa | all year | two harvests |
| Crude oil | Jun to Nov | Atlantic hurricane season |
| Copper | all year | no season assumed |
| Pork belly, lean hogs | Jun to Aug | summer heat slows weight gain |

The same regression on all months is reported beside it as a second look,
not as the main test.

## Family and correction

The family is nine tests: coffee, cocoa, wheat, corn, soybeans, natural gas,
crude oil, copper, pork belly. Benjamini-Hochberg at 10%. Gold is the placebo
and lean hogs the futures partner of pork belly; both are reported, neither is
in the family.

## Checks on the test itself

1. Gold. It must not react.
2. Shuffled weather. Revisions are shuffled among days of the same calendar
   month (across years), 999 times, seed 42. This keeps the season and breaks
   the link to the day. The share of shuffles with a Wald statistic at least
   as large as the real one is a second p-value, free of assumptions about
   the errors.
3. Timing. The same regression with the revision of 2 and 1 days earlier and
   1 and 2 days later. If prices react on the day and the dates are aligned
   correctly, the real day stands out. A reaction to a later day's revision
   would mean a date error, or that the market knew before the 00 UTC run
   (other forecast models run earlier).
4. Wrong region. Each series is also run with the weather of every other
   region. Its own region should rank near the top.

## Second looks, not tests

- 31-run average in place of the control run.
- All months.
- Each year on its own.

## Storage comparison

Not fixed yet. The storage score must be written down from outside sources
before the reactions are compared with it.

## Changes after this date

- 22 December 2026, when coding, before the first run: where the previous
  day has no return (the day after a contract switch), return(t-1) is set to
  0 so the day is kept. The rules above did not say what to do.
- 22 December 2026, after the first run: lean hogs moved into the family at
  François's request, making it ten tests. This was decided with the first
  results already seen (lean hogs p = 0.036), so it is not a blind choice.
  It changes no verdict: with ten tests the thresholds are 0.010 for the
  smallest p-value (natural gas, 0.0114) and 0.020 for the second (lean hogs,
  0.036), and neither passes.
