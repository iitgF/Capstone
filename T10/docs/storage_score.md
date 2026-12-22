# Storage score for the T10 commodities

Written on 22 December 2026, after the reaction test had been run and its
results seen. The score is therefore built only from outside figures with one
mechanical rule, so that there is nothing to tune. It has not yet been
compared with the reactions. Status: DRAFT, waiting for François's check.

## The rule

Score = weeks of use held in stock = 52 x stocks / annual use.

The theory of storage says a shock moves the price less when stocks are large
relative to use. Weeks of use measures exactly that, in one unit for all
goods. The comparison with reactions will use the rank (and the logarithm,
because gold is far from the rest).

## The figures

| Series | Stocks | Annual use | Weeks | Basis | Source | Checked |
|---|---|---|---|---|---|---|
| Lean hogs | none: live animals must be sold within days of reaching weight | | 0 | US | by nature of the good | n/a |
| Pork belly | 436 million lb frozen pork, 31 Aug 2026 | about 28,200 million lb (four times the first quarter of 2026, 7,050) | 0.8 | US | USDA Cold Storage, Sep 2026 [1]; WASDE Dec 2026 [2] | Yes, annual figure is an approximation |
| Copper | 1.012 million t on the three exchanges, early 2026 | about 28 million t refined | 1.9 | world | mining.com [3]; use figure from general knowledge | Stocks yes, use NO |
| Crude oil | about 420 million barrels US commercial | about 16.5 million barrels a day refinery input | 3.6 | US | general knowledge of EIA figures | NO |
| Natural gas | about 3,000 bcf working gas on average over a year | about 33,000 bcf | 4.7 | US | general knowledge of EIA figures | NO |
| Coffee | 26.3 million bags, 2026/27 | 179.7 million bags | 7.6 | world | USDA, reported by StoneX [4] | Yes |
| Corn | 281.4 million t, 2026/27 | 1,310.0 million t | 11.2 | world | WASDE Dec 2026 [2] | Yes |
| Cocoa | 1.112 million t, 30 Sep 2025 | about 4.8 million t grindings | 12.0 | world | ICCO [5]; grindings from general knowledge | Stocks yes, use NO |
| Soybeans | 124.1 million t, 2026/27 | 442.7 million t | 14.6 | world | WASDE Dec 2026 [2] | Yes |
| Wheat | 282.9 million t, 2026/27 | 829.1 million t | 17.7 | world | WASDE Dec 2026 [2] | Yes |
| Gold | about 216,000 t above ground | about 4,900 t a year | about 2,300 | world | general knowledge of World Gold Council figures | NO |

## Weak points, stated openly

1. Five figures are from general knowledge and must be checked against the
   named sources before the comparison is run.
2. The basis is mixed: US for the goods priced in the US market (gas, crude,
   pork), world for the rest. US figures would change the grains (US corn 6.0
   weeks, US wheat 21.0, US soybeans 3.4, from the same WASDE).
3. Copper counts only stocks visible on exchanges. Copper keeps for ever and
   much of it is held off exchange, so its true score is higher and unknown.
4. One year's snapshot stands in for 2020 to 2026. Stocks moved a lot over
   that time (cocoa and coffee were much tighter in 2024).
5. Eleven points, with gold alone at one end, can describe a pattern but
   cannot prove one.

## Sources

[1] USDA NASS, Cold Storage, September 2026. https://esmis.nal.usda.gov/sites/default/release-files/796075/cost0926.txt
[2] USDA, World Agricultural Supply and Demand Estimates, December 2026. https://usda.gov/oce/commodity/wasde/wasde1226.txt
[3] mining.com, global exchange copper stocks top 1 million tonnes. https://www.mining.com/copper-price-global-exchange-stocks-top-1-million-tonnes-first-time-in-21-years/
[4] StoneX, USDA sees coffee supply surplus. https://www.stonex.com/en/insights/usda-sees-coffee-supply-surplus-of-nearly-10-million-bags/
[5] ICCO, world cocoa bean stocks for the 2024/25 season. https://www.icco.org/world-cocoa-bean-stocks-for-the-2024-25-season/
