# Weather-Driven Delivery Risk

An end-to-end analytics pipeline that tests whether weather explains late last-mile deliveries.

**Question:** do rain or heat delay deliveries enough to justify weather-based dispatch rules?
**Answer (2022 data, 43,739 orders, 11 Feb to 6 Apr 2022):** no detectable weather effect. Rain was +1.35 min
(±4.58) and extreme heat was -0.45 min (±3.31) against clear weather. The weather band is associated with about
0.02% of the variation in delivery time, against 13.52% for order hour. A separate Grocery service
(26.5 min average) also distorts the headline on-time rate. See `docs/05_insights.md`.
> Status: Phase 1 (project setup). Sections below are filled in as phases complete.

## What it does
- **Python ingestion:** loads the order CSV and pulls historical weather and a daily 7-day forecast from the
  Open-Meteo API for 29 grid cells. The scripts are idempotent, with retries and timeouts.
- **dbt:** staging, intermediate and star-schema marts with 69 data tests, run on DuckDB (dev) and BigQuery (prod).
- **GitHub Actions:** a daily BigQuery run, pull-request CI, and published dbt docs with a lineage graph.
- **Dashboard:** Looker Studio (coming).

## Honest limitations
Association, not causation. The period is only about 7 weeks and very dry (no fog or heavy rain at order times).
Weather is matched to a 0.5 degree grid cell, not the street.

## Business problem
See `docs/01_BRD.md`.

## Architecture
_(Mermaid diagram added in Phase 8)_

## Stack
Python, DuckDB (dev), BigQuery (prod), dbt, GitHub Actions, Looker Studio.

## Setup
1. `python -m venv .venv` then activate it
2. `pip install -r requirements.txt`
3. Put `amazon_delivery.csv` in `data/` (gitignored)
4. `python ingestion/load_orders.py` (loads the raw table)
5. `python ingestion/backfill_weather.py` (historical weather, one API call per grid cell)
6. `python ingestion/pull_forecast.py` (7-day forecast snapshot)
7. `cd dbt_project && dbt debug --target dev`
8. `python -m pytest`

## Data sources and credits
- Orders: Kaggle "Amazon Delivery Dataset" by Sujal Suthar (MIT licence, see `data/raw/DATA_LICENSE.md`).
- Weather: [Open-Meteo.com](https://open-meteo.com) (CC BY 4.0).

## Results, limitations, dashboard, dbt docs
_(Added in Phases 5 to 8)_







