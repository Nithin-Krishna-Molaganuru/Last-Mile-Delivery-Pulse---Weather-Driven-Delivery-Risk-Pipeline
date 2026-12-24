# Business Requirements Document (BRD): Weather-Driven Delivery Risk
**Version:** 2.0 (final)  **Domain:** Last-mile delivery  **Stakeholders:** Ops Manager, Dispatch Lead  **Status:** Delivered

## 1. Business problem
Late deliveries are suspected to be driven by weather, but orders were never linked to objective weather data. The weather label stored in the
source file is unreliable (on the same date and the same roughly 11 km cell it carried about 5.8 different labels on average), so weather is taken
from Open-Meteo instead. The business needs to know whether weather explains late deliveries and, if it does, which days to prepare for.

## 2. Objectives and KPIs
| ID | Requirement |
|---|---|
| BR-01 | Load orders into a raw layer unchanged and reconcile to 43,739 rows |
| BR-02 | Attach Open-Meteo weather to each order at store grid cell + date + hour |
| BR-03 | On-time rate (on time = delivery time of 160 minutes or less) |
| BR-04 | Average delivery time |
| BR-05 | 3, 4, 5, 7 | `weather_band_rules` seed, Q2 and Q11, dashboard table | Delay by band with 95% intervals in `phase5_results.txt`; the dashboard table matches BigQuery and the Phase 5 results after the weather snapshot was frozen (A-15) | Met |
| BR-06 | Flag high-risk location-days from the 7-day forecast |
| BR-07 | Quantify and handle invalid coordinates and nulls, with counts |
| BR-08 | Daily orchestrated pipeline with tests and a public dbt docs site |
| BR-09 | Two-page dashboard whose KPIs reconcile to SQL on the marts |

### KPI definitions (the same in dbt and in the dashboard)
| KPI | Definition |
|---|---|
| Orders | `count(*)` of `marts.fact_deliveries` |
| On-time rate | `sum(is_on_time) / count(*)`, where `is_on_time = 1` when `delivery_time_min <= 160` |
| Average delivery time | `avg(delivery_time_min)` |
| Delay minutes | `greatest(delivery_time_min - 160, 0)`; average delay = `avg(delay_minutes)` |
| Weather band | First matching rule in the `weather_band_rules` seed for the order hour at the store cell |
| Flagged location-days | `sum(risk_flag)` in `marts.fact_forecast_risk` |

## 3. Scope
**In scope:** the Kaggle Amazon Delivery Dataset (2022); Open-Meteo historical and forecast weather; a dbt star schema; BigQuery and DuckDB; GitHub Actions; Looker Studio.
**Out of scope:** real-time routing, machine learning, causal claims, traffic data (only the unreliable in-file label exists).

## 4. Data profile (from code run in the project)
| Item | Result |
|---|---|
| Orders | 43,739 (unique `Order_ID`), 16 columns |
| Date range | 2022-02-11 to 2022-04-06: a 55-day span, 44 distinct order dates, 11 days without orders |
| Delivery time (minutes) | 10 to 270; mean 124.9; median 125; standard deviation 51.9 |
| Valid locations | 40,046 orders; 3,693 have invalid store coordinates |
| Weather grid cells | 29 cells of 0.5 degrees |
| Orders matched to weather | 39,997 of 39,997 joinable orders (100%); 3,742 unmatched by design |
| Historical weather rows | 38,280 (29 cells x 1,320 hours), a frozen snapshot |
| Forecast rows per daily snapshot | 4,872 (29 cells x 168 hours) |

## 5. Assumptions and decisions
See `03_assumptions_and_limitations.md` for the full log (A-01 to A-15). The decisions that shape the results are:
on time = 160 minutes or less (the 75th percentile), invalid coordinates flagged and kept but excluded from weather analysis,
weather keyed to the store's 0.5 degree cell, Open-Meteo historical-forecast (frozen snapshot) as the weather source, and Grocery reported separately.

## 6. Requirements traceability matrix (final)
| Req | Phase | Deliverable | Evidence | Status |
|---|---|---|---|---|
| BR-01 | 2 | `ingestion/load_orders.py` | Raw rows equal source rows (43,739); repeated runs unchanged; CI and daily pipeline green | Met |
| BR-02 | 2, 4 | `backfill_weather.py`, `load_weather_snapshot.py`, `int_deliveries_weather` | 39,997 of 39,997 joinable orders matched; singular test `assert_no_weather_gaps_for_orders` passes | Met |
| BR-03 | 4, 5, 7 | `fact_deliveries`, dashboard card | On-time 76.95%; BigQuery query and dashboard card agree | Met |
| BR-04 | 4, 5, 7 | `fact_deliveries`, dashboard card | Average 124.9 min (card shows 124.91); BigQuery query agrees | Met |
| BR-05 | 3, 4, 5, 7 | `weather_band_rules` seed, Q2 and Q11, dashboard table | Delay by band with 95% intervals in `phase5_results.txt`; the dashboard table matches BigQuery and the Phase 5 results after the weather snapshot was frozen (A-15) | Met |
| BR-06 | 2, 4, 7 | `pull_forecast.py`, `fact_forecast_risk` | 203 location-days (29 cells x 7 days) built daily; 0 flagged because no band showed a delay effect (A-13) | Partially met |
| BR-07 | 0, 3 | Staging rules and tests | Counts in section 4 and the data-quality log; 69 data tests pass | Met |
| BR-08 | 6 | Three GitHub Actions workflows, dbt docs site | Daily pipeline green on its schedule and on a manual re-run with the same counts; CI green on pull requests; docs live. Incremental model runs on DuckDB and is a table on BigQuery (A-14) | Met, with a documented exception |
| BR-09 | 7 | Looker Studio dashboard | Page 1 cards 43,739 / 76.95% / 124.91 / 8.39 and page 2 cards 203 / 0 / 13 / 35.3 match BigQuery queries. Public link to be added to the README | Partially met until the public link is added |

## 7. Success criteria
- 100% reconciliation between SQL and dashboard cards: achieved for both pages.
- At least 4 quantified recommendations backed by SQL: 7 are in `05_insights.md`.
