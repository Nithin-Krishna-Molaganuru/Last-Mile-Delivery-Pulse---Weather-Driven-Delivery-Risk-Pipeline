# Phase 5: Business insights (BRD BR-03 to BR-06)

All numbers come from `docs/phase5_results.txt`, produced by `scripts/run_analysis.py` on the marts.
Every finding is an **association in 2022 order data, not proof of cause**.
Reconciliation: Q2 band totals equal `fact_deliveries` (43,739 orders, 5,463,248 delivery minutes).

## Headline
On this data, weather (Open-Meteo) does **not** show a detectable effect on delivery time. Order hour, a separate
Grocery service, and a few locations matter far more.

## Insights and recommended actions

### 1. Weather shows no detectable effect on delivery time (Q2, Q8, Q9, Q11)
- Versus clear weather (38,695 orders, 125.1 min): rain (533 orders) is +1.35 min, 95% interval +/-4.58; extreme heat of 38 C or more (769 orders) is -0.45 min, +/-3.31. Both intervals include zero.
- Correlation of delivery time with temperature, precipitation, wind gusts, cloud cover and visibility: all between -0.029 and +0.017 (39,997 orders).
- Share of delivery-time variation associated with the weather band: 0.02%, against 13.52% for order hour.
- Non-grocery orders only (Q11a): rain +1.29 +/-4.29, heat -0.40 +/-2.95. Evening peak, non-grocery (Q11b): rain +1.17 +/-9.19 (138 orders); no extreme-heat orders fall in the evening hours, so heat cannot be tested there.
- **Action:** do not build weather-triggered dispatch rules from this data. Keep weather as an informational outlook and re-test with a longer period that includes a wetter season.
- **Caveat:** the period is Feb to Apr 2022 and very dry (no fog or heavy-rain hours at order times, maximum 3.4 mm per hour). The result says nothing about monsoon or heavy-rain conditions. Weather is matched to a 0.5 degree grid cell, not the street.

### 2. The evening peak is the biggest operational lever (Q7)
- Hours 19 to 21 average 146.4 to 148.6 min with 58.2 to 60.4% on time. Hours 8 to 10 average 92.5 to 93.0 min with 98.5 to 99.3% on time.
- 17:00 to 23:59 holds 31,516 orders (72.05% of all orders); hours 19 to 21 alone hold 13,746 (31.4%).
- Delivery time jumps by steps: +32.4 min from hour 10 to 11, +17.3 from hour 18 to 19, and -36.0 from hour 21 to 22. Sharp steps look like shift or slot rules, not a gradual weather or traffic curve.
- **Action:** Dispatch Lead reviews rider capacity and slot rules for 19:00 to 21:59, and tracks on-time rate by hour as a standing KPI.
- **Caveat:** order hour also stands in for order volume, rider availability and category mix; those were not separated here.

### 3. Grocery is a different service and blurs the headline KPI (Q12, Q9)
- Grocery: 2,691 orders (6.15%), average 26.5 min, 100% on time. All other categories: 41,048 orders, average 131.4 min, 75.43% on time.
- The blended on-time rate (76.95%) therefore overstates the performance of non-grocery deliveries.
- Product category is associated with 23.56% of the variation in delivery time, and in my check the other 15 categories only range 129.4 to 132.9 min on average, so Grocery drives it.
- **Action:** report on-time rate separately for Grocery and non-grocery, and set separate targets.
- **Caveat:** the data does not say why Grocery is faster (for example a different fulfilment model).

### 4. Weekday differences are small and need more weeks to trust (Q6, Q9)
- Wednesday is slowest (131.7 min, 71.07% on time); Thursday (119.8 min, 81.42%) and Tuesday (120.3 min, 80.60%) are fastest; other days are 124.8 to 126.9 min.
- Weekday is associated with only 0.53% of variation.
- **Action:** monitor Wednesday staffing; act only if the pattern persists over more weeks.
- **Caveat:** only about 7 weeks of data, so a few unusual dates can create a weekday pattern.

### 5. A few locations recur among the worst days (Q4)
- The 15 worst store-cell days (at least 20 orders) average 154.3 to 169.8 min, against 124.9 overall. Cell 13.0N 80.5E appears 4 times (6, 12, 14 and 18 March 2022); 22.5N 76.0E and 22.5N 73.0E appear twice each.
- 14 of the 15 had no rain at order hours (maximum precipitation 0.0 mm; one day had 2.3 mm), and maximum temperatures ranged from 18.9 to 38.3 C, so weather does not explain them.
- **Action:** Dispatch Lead reviews cell 13.0N 80.5E, checking its hour and category mix first.
- **Caveat:** the days were picked because they were the worst, so some of the gap is chance; hour and category mix were not checked, and that cell's overall average was not computed.

### 6. Orders without weather are not a random slice (Q2)
- The 3,742 orders without a weather match (8.56%) average 122.8 min against 125.1 for clear, a gap of -2.27 min (+/-1.73, excludes zero), with 78.35% on time.
- 3,693 of them have invalid store coordinates (8.44% of all orders) and 49 have no order time.
- **Action:** raise a data-quality ticket to fix coordinate capture at the source. Until then they stay in the KPIs but are excluded from the weather analysis.
- **Caveat:** the gap is small, and the data cannot say why these orders differ.

### 7. The 7-day outlook flags nothing, by design (Q10)
- Snapshot of 2026-12-16: 203 location-days over 7 days, 0 flagged (no band is marked adverse), none at 38 C or more (hottest 36.0 C, 19.0N 73.0E on 2026-12-20), and 14 location-days with rain forecast.
- **Action:** show the outlook on the dashboard as information only. Do not change dispatch based on it.
- **Caveat:** the forecast is for December while the history covers Feb to Apr, a seasonal mismatch, and no band was ever shown to be risky.

## Data caveats
- 44 of the 55 calendar days in the range have orders; 11 days have none (19 to 28 Feb and 22 Mar), so rolling 7-day figures around those gaps (Q5) are unreliable.
- The in-file Traffic label is associated with 13.25% of variation and the in-file Weather label with 4.72%, but their origin is unknown and the Weather label does not match measured weather. Neither is used for conclusions.
- Under-25 C hours show 121.6 min against 124.6 to 126.8 min in warmer bins (Q8a), but correlation with temperature is only 0.014. This may reflect time of day; it was not tested.
