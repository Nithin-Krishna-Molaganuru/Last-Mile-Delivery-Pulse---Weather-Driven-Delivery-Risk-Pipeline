# Career pack: Last-Mile Delivery Pulse (weather-driven delivery risk pipeline)

All numbers below come from code runs in this project. Replace nothing with a number you have not seen in your own results.

## 1. Resume bullets (pick 5 or 6)
- Built an automated ELT pipeline (Python, DuckDB, BigQuery, dbt, GitHub Actions) linking **43,739 delivery orders** to hourly Open-Meteo weather for **29 grid cells**, with a 7-day forecast refreshed every morning at 08:00 IST.
- Modelled a dbt star schema (**11 models, 1 seed, 69 data tests** including singular and custom generic tests); the fact table reconciles to staging with **zero difference** in rows and delivery minutes, and the order-to-weather join has no fan-out.
- Engineered idempotent ingestion with retries, timeouts, polite request pacing, primary-key upserts on DuckDB and partition-replace load jobs on BigQuery, covered by **13 pytest tests**.
- Analysed weather against delivery time with 95% intervals and variance shares: rain **+1.35 min (+/-4.58)** on 533 orders and the weather band explained **0.02%** of variation, against **13.5%** for order hour; reported the null result honestly.
- Found that the Grocery service averages **26.5 min (100% on time)** against **131.4 min (75.43%)** for other orders, and that **72%** of orders fall in the 17:00 to 23:59 window; recommended separate SLAs and evening capacity review.
- Set up CI/CD with GitHub Actions (pull-request checks, scheduled BigQuery run, auto-published dbt docs with lineage) and a two-page Looker Studio dashboard whose KPIs **reconcile to BigQuery SQL**, all on free tiers.

## 2. LinkedIn project description
**Last-Mile Delivery Pulse: does weather really cause late deliveries?**
I built an end-to-end analytics pipeline to test a common operations belief: that weather drives late deliveries. It links 43,739 orders to hourly Open-Meteo weather, builds a tested dbt star schema on BigQuery, refreshes a 7-day outlook every morning with GitHub Actions, and serves a Looker Studio dashboard. The answer on this data was no: weather explained 0.02% of the variation in delivery time, while order hour explained 13.5% and the Grocery service was a separate, much faster operation. Everything runs on free tiers, is tested, and is documented, with a public dbt docs site. Stack: Python, dbt, BigQuery, DuckDB, GitHub Actions, Looker Studio. Links: repository, dashboard, dbt docs.

### Three-post series outline
1. **The null result.** Hook: "I expected weather to explain late deliveries. It explained 0.02%." Show the weather-band table with intervals, say what that does and does not prove, and what I checked (grocery split, evening peak).
2. **What actually moved the numbers.** The evening 19:00 to 21:59 peak (about 59% on time), Grocery at 26.5 minutes, and what an ops manager could do. Include the dashboard screenshot.
3. **How I built it for free.** The pipeline diagram, idempotent loads, dbt tests that caught real issues (placeholder `NaN` text, invalid coordinates), and BigQuery sandbox limits I designed around.

## 3. 60-second pitch
"I built a pipeline that answers one business question: does weather cause late deliveries? It takes 43,739 delivery orders, pulls hourly weather for every store location from a free API, and joins them in dbt with tests that make sure no order is lost or double-counted. It runs every morning on GitHub Actions and feeds a Looker Studio dashboard. The finding was that weather had almost no detectable effect: it explained 0.02% of the variation in delivery time. The real drivers were the order hour, with the evening peak at only about 59% on time, and a separate Grocery service that is always fast. I reported that honestly, with confidence intervals, and recommended capacity and reporting changes instead of weather rules."

## 4. Five-minute walkthrough script
1. **Problem (30 s).** Ops think weather causes late deliveries; there was no objective weather data linked to orders, and the weather label in the file was unreliable.
2. **Architecture (60 s).** Show the README diagram: Python loads orders and Open-Meteo weather into a raw layer, dbt cleans, bands and joins, marts feed the dashboard, GitHub Actions automates it.
3. **Data quality (45 s).** 3,693 invalid store coordinates, placeholder `NaN` text, midnight pickups. Flagged, tested and documented rather than silently dropped.
4. **Modelling (45 s).** Grain, star schema, weather bands in a seed file, no fan-out because weather is unique per cell, date and hour; singular test proves the fact table equals staging.
5. **Results (60 s).** Open the dashboard: weather bands within noise, order-hour chart, Grocery split.
6. **Automation (45 s).** Show the green daily run and the dbt docs lineage graph.
7. **Limits and next steps (15 s).** Seven weeks, mostly dry, association only; next, a full year of data and a frozen weather snapshot.

## 5. Twenty interview questions and answers
1. **What does the project do?** It links delivery orders to hourly weather and tests whether weather explains delays; a daily pipeline refreshes a 7-day outlook and a dashboard.
2. **What is the grain of your fact table?** One row per order (`order_id`), with keys to date, location cell and weather band.
3. **What is fan-out and how did you prevent it?** Fan-out is a join that multiplies rows, inflating totals. Weather is unique per cell, date and hour (tested), the join is a left join, and a singular test checks row count and total delivery minutes equal staging.
4. **Why a star schema?** One fact table with small dimensions is simple to query and easy for a BI tool to filter; keys are tested with relationships tests.
5. **What is idempotency and where did you use it?** Running a job twice gives the same result. Orders and weather tables are rebuilt or upserted by primary key; the forecast replaces only the same day's partition. I proved it by re-running and comparing counts.
6. **Explain your incremental model.** `int_forecast_hourly_banded` only processes the newest forecast snapshot, using `unique_key` so a same-day re-run replaces rows. On the BigQuery sandbox it is rebuilt as a table because incremental loads need MERGE, which the sandbox does not allow.
7. **Why DuckDB for development and BigQuery for production?** DuckDB is free, local and fast for tests and pull-request checks; BigQuery is the cloud warehouse the dashboard reads. dbt runs the same project against both.
8. **How is data tested?** 69 dbt tests (unique, not_null, accepted_values, relationships, a custom generic test, and singular tests for reconciliation and weather gaps) plus 13 pytest tests for the Python code.
9. **What data-quality problems did you find?** Invalid store coordinates (3,693), placeholder `NaN` text (91), midnight pickup times (828), agent ratings above 5 and ages under 18. I flagged and kept them, and fixed what was clearly wrong.
10. **How do you handle API limits?** Open-Meteo's free tier allows fewer than 10,000 calls a day; the pipeline uses about 58. Calls have timeouts, retries with growing waits, and a pause between calls. Weather is fetched per 0.5 degree cell, not per order.
11. **Why 0.5 degree grid cells?** The orders have 388 distinct store coordinates but weather varies slowly, so 29 cells cut API calls while keeping the weather representative; the cost is a coarser match.
12. **How is the pipeline scheduled?** A GitHub Actions workflow runs at 02:30 UTC (08:00 IST) with a manual trigger, and fails loudly if any step or test fails.
13. **How are secrets handled?** The service-account key is a GitHub Actions secret written to a file during the run and deleted at the end; `.env` and key files are git-ignored.
14. **What are BigQuery basics you used?** Datasets and tables, load jobs, partitioned tables, on-demand query pricing by bytes processed, and the no-card sandbox with its limits.
15. **What did the sandbox force you to change?** No DML or streaming, so raw data uses load jobs and the incremental model is a table there; tables expire after 60 days, so the daily run rebuilds everything.
16. **What was your result and how sure are you?** Weather explained 0.02% of variation; rain was +1.35 minutes with an interval of +/-4.58, so it is indistinguishable from zero. I am fairly sure about "no large effect" in this period, not about heavy rain or fog, which never occurred.
17. **Correlation versus causation?** Everything is association. For example, evening orders are slow, but hour also stands in for volume and rider availability, which I did not separate.
18. **How did you check the dashboard?** I reconciled the cards to BigQuery SQL: 43,739 orders, 76.95% on time, 124.9 minutes, 8.39 minutes delay on page 1, and 203 location-days, 0 flagged on page 2.
19. **What would you improve?** Freeze a snapshot of the 2022 weather for reproducibility, add a full year of data including the wet season, investigate the alternating-day volume pattern, and generate full dbt docs from BigQuery.
20. **What was the hardest problem?** Designing around the free sandbox limits and finding that the weather values differed slightly between pulls, which led to a reproducibility fix.

## 6. Talking about the career gap
Structure (fill the first sentence in your own words; keep it short and factual):
"[One sentence on why there was a gap.] During that time I focused on becoming job-ready in analytics. I came from Fisheries Science, so I built my analytics skills in SQL, Python and dbt and completed two end-to-end projects: a credit-risk analysis with PostgreSQL and Power BI, and this weather-driven delivery pipeline with automated tests, a daily schedule and a public dashboard. Both are documented, so you can see exactly what I can do."
Tips: say it once, calmly, then move to the project; do not apologise; end with something concrete you can do for the team.

## 7. Two-week plan
| Day | Task |
|---|---|
| 1 | Fix the five dashboard items, add the public link to the README, save four screenshots into `docs/images/` |
| 2 | Run the BigQuery checks for the weather difference between pulls and freeze a snapshot if needed |
| 3 | Push all documents; check the README renders (Mermaid diagram, badges) |
| 4 | Record a 3 to 5 minute screen walkthrough of the dashboard and the docs site |
| 5 | Update the resume with the chosen bullets; add the project link and the dbt docs link |
| 6 | Rewrite the LinkedIn About and add the project; post 1 |
| 7 | Practise the 60-second pitch and the walkthrough aloud |
| 8 | Practise questions 1 to 10 aloud with a timer |
| 9 | Post 2; connect with 10 analytics recruiters or hiring managers |
| 10 | Practise questions 11 to 20 and the gap answer |
| 11 | Apply to 5 roles (Data Analyst, BI Analyst, Junior Analytics Engineer) with a tailored sentence about the project |
| 12 | Post 3; apply to 5 more roles |
| 13 | Mock interview with a friend using the walkthrough script |
| 14 | Review responses, fix any README or dashboard gaps found, apply to 5 more roles |
