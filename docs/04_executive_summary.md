# Executive summary: does weather drive late deliveries?

**Question.** Operations suspected that weather causes late deliveries. We linked 43,739 orders (11 Feb to 6 Apr 2022) to hourly weather from Open-Meteo at the store's location and tested the idea.

**Answer.** On this data, no. Compared with clear weather, rain (533 orders) added +1.35 minutes (95% interval +/-4.58) and extreme heat of 38 C or more changed delivery time by less than about half a minute, both within normal variation. The weather band is associated with 0.02% of the variation in delivery time. Order hour is associated with 13.52%.

**What does drive delivery performance**
- **Evening peak.** Orders at 19:00 to 21:59 average 146 to 149 minutes and are about 59% on time, against about 93 minutes and 98% on time at 08:00 to 10:59. 72% of orders arrive between 17:00 and 23:59.
- **Grocery.** 2,691 Grocery orders average 26.5 minutes and are 100% on time; all other orders average 131.4 minutes and are 75.43% on time. The blended on-time rate of 76.95% hides this.
- **Location and weekday.** A few store areas recur among the worst days, and Wednesday is the slowest weekday (71.07% on time); both need more weeks of data.

**Recommended actions**
1. Do not build weather-triggered dispatch rules from this data; keep the 7-day outlook as information.
2. Review rider capacity and slot rules for 19:00 to 21:59.
3. Report on-time rate separately for Grocery and other orders, with separate targets.
4. Review the store area 13.0N 80.5E, checking order hour and category mix first.
5. Fix coordinate capture at the source (8.4% of orders have invalid store coordinates).
6. Re-test with a full year of orders, including the wet season, before concluding that weather never matters.

**What was built.** An automated pipeline that loads orders and weather daily, tests the data (69 automatic tests plus 13 code tests), publishes a documented model (dbt docs site) and feeds a two-page dashboard: operations overview and a 7-day weather outlook. It runs for free on GitHub Actions and the BigQuery sandbox.

**Caveats.** Association only; about 7 weeks of mostly dry weather; weather matched to a 55 km grid cell; 8.6% of orders could not be matched to weather.

**Links.** Dashboard: https://datastudio.google.com/reporting/73449615-e042-49d7-b211-8af938e6b5e1.
           dbt docs: https://nithin-krishna-molaganuru.github.io/weather-delivery-risk/
