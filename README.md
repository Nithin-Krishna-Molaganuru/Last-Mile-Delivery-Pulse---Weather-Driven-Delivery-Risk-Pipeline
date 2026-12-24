# Last-Mile Delivery Pulse: Weather-Driven Delivery Risk Pipeline

![CI](https://github.com/Nithin-Krishna-Molaganuru/weather-delivery-risk/actions/workflows/ci.yml/badge.svg)
![Daily pipeline](https://github.com/Nithin-Krishna-Molaganuru/weather-delivery-risk/actions/workflows/daily.yml/badge.svg)

An automated analytics pipeline that links **43,739 last-mile delivery orders (Feb to Apr 2022)** to hourly weather from
[Open-Meteo](https://open-meteo.com), tests whether weather explains late deliveries, and refreshes a 7-day weather outlook
every morning. Built with Python, DuckDB, BigQuery, dbt, GitHub Actions and Looker Studio, using free tiers only.

**Live links**
- Dashboard (Looker Studio): https://datastudio.google.com/reporting/73449615-e042-49d7-b211-8af938e6b5e1
- dbt docs and lineage graph: https://nithin-krishna-molaganuru.github.io/Last-Mile-Delivery-Pulse---Weather-Driven-Delivery-Risk-Pipeline/
- Project documents: [`docs/`](docs/)

## Headline findings
1. **No detectable weather effect.** Against clear weather, rain (533 orders) is +1.35 min (95% interval +/-4.58) and extreme heat of 38 C or more is within about +/-0.5 min. The weather band is associated with 0.02% of the variation in delivery time; order hour is associated with 13.52%.
2. **Order hour is the biggest lever.** Hours 19 to 21 average 146 to 149 min (58 to 60% on time); hours 8 to 10 average about 93 min (98 to 99% on time). 72% of orders are placed between 17:00 and 23:59.
3. **Grocery is a separate, fast service:** 2,691 orders, 26.5 min, 100% on time, against 131.4 min and 75.43% for all other orders. The blended on-time rate is 76.95%.
All findings are associations in one 7-week period, not proof of cause. Details: [`docs/05_insights.md`](docs/05_insights.md).
![Operations overview](docs/images/dashboard_operations_overview.png)
![Next 7 days outlook](docs/images/dashboard_next_7_days.png)
![Lineage graph](docs/images/lineage_graph.png)

## Architecture
```mermaid
flowchart LR
  A["amazon_delivery.csv<br/>43,739 orders"] --> B["Python ingestion<br/>retries, idempotent"]
  W1["Open-Meteo<br/>historical-forecast API"] --> B
  W2["Open-Meteo<br/>forecast API (7 days)"] --> B
  B --> C[("raw layer<br/>DuckDB dev / BigQuery prod")]
  C --> D["dbt staging<br/>clean and type"]
  D --> E["dbt intermediate<br/>weather bands, order-weather join"]
  E --> F["dbt marts<br/>star schema"]
  F --> G["Looker Studio dashboard"]
  F --> H["SQL analysis"]
  I["GitHub Actions<br/>daily + pull request"] -.-> B
  I -.-> D
  D -.-> J["dbt docs<br/>GitHub Pages"]
```

## What the pipeline does
1. **Extract:** load the orders CSV unchanged; load a frozen snapshot of the 2022 hourly weather for 29 store grid cells (0.5 degrees), originally pulled from Open-Meteo; fetch today's 7-day forecast live.
2. **Load:** raw tables go to DuckDB (local and pull-request checks) or BigQuery (daily run, using load jobs).
3. **Transform (dbt):** clean and type the data, assign each weather hour a band (clear, rain, heavy_rain, extreme_heat, fog) from a seed file, and join each order to the weather at its store cell and order hour with no fan-out.
4. **Test:** 69 data tests, including singular tests that check the fact table equals staging in rows and in delivery minutes.
5. **Serve:** a star schema (`fact_deliveries`, `fact_forecast_risk`, three dimensions) feeds the dashboard and the SQL analysis.
6. **Automate:** GitHub Actions runs the BigQuery build daily at 02:30 UTC (08:00 IST), checks every pull request, and publishes the dbt docs.

## Tech stack
| Layer | Tool |
|---|---|
| Ingestion | Python 3.12 (requests, pandas, duckdb, google-cloud-bigquery) |
| Warehouse | DuckDB (dev and CI), BigQuery sandbox (prod, no credit card) |
| Transformation and tests | dbt-core 1.12 with dbt-duckdb and dbt-bigquery |
| Orchestration and CI | GitHub Actions (daily schedule, pull-request checks, docs publishing) |
| Dashboard | Looker Studio on the BigQuery marts |
| Tests | pytest (13 tests), dbt (69 data tests) |

## Project structure
```
ingestion/          Python scripts: load_orders, load_weather_snapshot, backfill_weather, pull_forecast, publish_to_bigquery, common
dbt_project/        models (staging, intermediate, marts), seeds, macros, tests, analyses
scripts/            profile_weather.py, run_analysis.py
tests/              pytest unit tests
.github/workflows/  ci.yml, daily.yml, docs.yml
data/raw/           source orders CSV and its licence note
docs/               BRD, data dictionary, assumptions, insights, dashboard spec, executive summary, career pack
```

## Run it locally
```bash
python -m venv venv
venv\Scripts\activate                     # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python ingestion/load_orders.py           # raw orders into data/dev.duckdb
python ingestion/load_weather_snapshot.py # frozen 2022 weather in data/raw (backfill_weather.py makes a new snapshot)
python ingestion/pull_forecast.py         # 7-day forecast snapshot
cd dbt_project
dbt build                                 # seeds, models and tests (expect PASS=81)
cd ..
python -m pytest                          # expect 13 passed
python scripts/run_analysis.py            # prints the Phase 5 analysis
```

## Run it in the cloud (free)
Create a Google Cloud project **without billing** (BigQuery sandbox), a service account with the BigQuery Admin role and a JSON key.
Add two GitHub Actions secrets, `GCP_PROJECT_ID` and `GCP_SA_KEY`, then run the **Daily pipeline (BigQuery)** workflow. In Settings, Pages, set the source to GitHub Actions to publish the docs.
Sandbox facts that shaped the design: no DML or streaming (so raw data uses load jobs and the incremental model is a table on BigQuery), tables expire after 60 days (so the daily run rebuilds everything), and storage is a 10 GiB lifetime quota.

## Documentation
| Document | Contents |
|---|---|
| [`docs/01_BRD.md`](docs/01_BRD.md) | Business requirements, KPI definitions, final traceability matrix |
| [`docs/02_data_dictionary.md`](docs/02_data_dictionary.md) | Every table and column |
| [`docs/03_assumptions_and_limitations.md`](docs/03_assumptions_and_limitations.md) | Assumptions log, data-quality findings, limitations |
| [`docs/04_executive_summary.md`](docs/04_executive_summary.md) | One-page summary |
| [`docs/05_insights.md`](docs/05_insights.md) | Seven insights with recommended actions |
| [`docs/07_dashboard_spec.md`](docs/07_dashboard_spec.md) | Dashboard metric definitions and reconciliation SQL |
| [`docs/09_career_pack.md`](docs/09_career_pack.md) | Resume bullets, pitch, interview questions |

## Limitations
- Association only, not causation. One period of about 7 weeks (11 of its 55 days have no orders), mostly dry, with no fog or heavy-rain hours at order times.
- Weather is matched to a 0.5 degree grid cell (about 55 km), not the exact street, and is modelled data, not station readings.
- 8.6% of orders (3,742) cannot be matched to weather: 3,693 have invalid store coordinates and 49 have no order time.
- Historical weather is a frozen snapshot, because the API's 2022 values changed slightly between pulls (assumption A-15).
- The in-file Weather and Traffic labels are not used for conclusions.

## Credits and licences
- Orders: Kaggle "Amazon Delivery Dataset" by Sujal Suthar, MIT licence (notice in `data/raw/DATA_LICENSE.md`).
- Weather data by [Open-Meteo.com](https://open-meteo.com), licensed under CC BY 4.0.
- Code: MIT, see `LICENSE`.
