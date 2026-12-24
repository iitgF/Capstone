# T10 markets and weather regions: what is confirmed

Checked on 22 December 2026. This file records the source for every price
time and region weight used in T10, and what is still open.

## 1. When each price is set

NOAA's 00 UTC forecast is complete to day 10 at about 05:30 UTC (upload times
of three past runs on NOAA's S3 store). The earliest T10 settlement is cocoa,
at 11:50 New York time, which is 15:50 UTC in summer and 16:50 UTC in winter.
Every T10 price is therefore set at least 10 hours after the same day's
forecast is public.

| Series | Settlement window (local) | Source | Status |
|---|---|---|---|
| Cocoa | 11:48 to 11:50 New York | ICE Futures U.S. Settlement Window, February 2026 [1] | Confirmed |
| Coffee | 12:23 to 12:25 New York | [1] | Confirmed |
| Cotton | 14:14 to 14:15 New York | [1] | Confirmed |
| Corn, soybeans | 13:14 to 13:15 Chicago | CME Daily Settlement Time Details [2] | Confirmed |
| Wheat (KC hard red winter) | 13:14 to 13:15 Chicago | CME KC HRW settlement page [3] | Confirmed |
| Lean hogs | 12:59:30 to 13:00 Chicago | [2] | Confirmed |
| Milk (Class III) | 13:09:30 to 13:10 Chicago | [2] | Confirmed |
| Crude oil, natural gas | 14:28 to 14:30 New York | [2] | Confirmed |
| Gold | 13:29 to 13:30 New York | [2] | Confirmed |
| Copper | 12:59 to 13:00 New York | [2] | Confirmed |
| Palladium | 12:58 to 13:00 New York | [2] | Confirmed |
| Pork belly (cash) | Report published about 14:55 | Publication times of all 248 reports in 2026, from the USDA API: 233 between 14:00 and 15:00, 13 after 15:00, 2 at about 07:10 | Confirmed as an afternoon price. The time zone of the stamp is assumed to be US Central. The two morning stamps look like late reports for the day before and need a rule |
| Thermal coal (API2) | Not published | The CME contract page gives trading hours but no daily settlement time [4] | Open. Trading runs through the European and US day, so a same-day rule is still safe |

[1] https://www.ice.com/publicdocs/futures_us/Settlement_Window.pdf
[2] https://cmegroupclientsite.atlassian.net/wiki/spaces/EPICSANDBOX/pages/457085528/Daily+Settlement+Time+Details
[3] https://cmegroupclientsite.atlassian.net/wiki/spaces/EPICSANDBOX/pages/457321296/Kansas+City+Hard+Red+Wheat
[4] https://cmegroup.com/trading/energy/coal/coal-api-2-cif-ara-argus-mccloskey_contract_specifications.html

Two cautions:

- Yahoo's daily "close" is taken to be the settlement price. That has not
  been checked against exchange settlement files.
- Holidays with early closes move the windows. They are rare and are not
  handled.

## 2. Weather regions and weights

| Series | Region and weights | Source | Status |
|---|---|---|---|
| Corn | Iowa 2,772, Illinois 2,354, Nebraska 2,027, Minnesota 1,698 (million bushels, 2025). Together 52% of the US | USDA NASS Crop Production 2025 Summary [5] | Confirmed |
| Wheat | Kansas 346.8, Oklahoma 106.4, Texas 85.1 (million bushels of winter wheat, 2025). About 67% of the US hard red winter class (804.4) | USDA NASS Small Grains 2025 Summary [6] | Confirmed, with one assumption: all winter wheat in these states is counted as hard red winter |
| Pork belly, lean hogs | Iowa 25.3, Minnesota 9.4, North Carolina 7.9 (million head, 1 December 2025). Together 56% of the US | USDA NASS Quarterly Hogs and Pigs, December 2025 [7] | Confirmed |
| Coffee | Minas Gerais: 25.17 of Brazil's 35.76 million bags of arabica in 2025, or 70% | Conab, reported by Noticias Agricolas [8] | State confirmed. The split between Sul de Minas, Cerrado and Matas de Minas (2:1:1) is NOT confirmed |
| Copper | Chile 23% and Peru 12% of world output. Antofagasta region 59% of Chile in 2025 | Proposal's world shares; Redimin for Antofagasta [9] | Chile confirmed from a trade publication, not from Cochilco directly. The Peru point is NOT confirmed |
| Soybeans | Brazil 42%, US 27% of world output, each split over two points | Proposal's world shares | Country shares as in the proposal. The points inside Brazil and the US are NOT confirmed |
| Cocoa | Cote d'Ivoire 38%, Ghana 12% of world output | Proposal's world shares | Country shares as in the proposal. Points inside each country are NOT confirmed |
| Natural gas | Nine large US metro areas, weighted by population | Design choice | Not a production figure. Not checked against gas use by region |
| Crude oil | Four US Gulf Coast points, equal weights | Design choice | Chosen for storm exposure |
| Gold | Reuses natural gas weather | Placebo | By design |

[5] https://esmis.nal.usda.gov/sites/default/release-files/795725/cropan26.txt
[6] https://esmis.nal.usda.gov/sites/default/release-files/5t34sj573/xs55pd582/3t947p85w/smgr0925.pdf
[7] https://esmis.nal.usda.gov/sites/default/release-files/795702/hgpg1225.txt
[8] https://www.noticiasagricolas.com.br/noticia/411984
[9] https://www.redimin.cl/ranking-las-regiones-de-chile-que-mas-cobre-producen

Each region is a handful of grid points, not an area average. That is a
simplification: a full production-weighted map would be better and is a
possible later improvement.

## Weather chosen for lean hogs (22 December 2026)

Region: the pork belly region (Iowa, Minnesota, North Carolina, weighted by
hog numbers). Lean hogs are now a tested series of their own.

| What to measure | Why | When |
|---|---|---|
| Heat: daily maximum temperature, and days above 32 C | Pigs cannot sweat. In heat they eat less and gain weight more slowly, so fewer and lighter hogs reach market, and sows conceive less (felt in supply about ten months later) | June to August |
| Cold snaps and winter storms: daily minimum temperature and snowfall days are not in the data, so minimum temperature and wind stand in | Transport to packing plants stops and plants close, which moves the cash price within days | December to February |

The reaction test already run uses mean temperature and rain in June to
August. The measures above are for the next step (features from observed
weather), and the winter months would be a new test, to be named before it is
run.
