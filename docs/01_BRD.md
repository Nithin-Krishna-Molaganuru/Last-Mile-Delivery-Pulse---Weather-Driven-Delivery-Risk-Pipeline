# Business Requirements Document (BRD) - Weather-Driven Delivery Risk
**Version:** 1.0 (Phase 0)  **Domain:** Last-mile delivery  **Stakeholders:** Ops Manager, Dispatch Lead

## 1. Business problem
Operations suspect weather drives late deliveries, but orders are not linked to objective weather. The file's own `Weather` label is unreliable (about 5.8 different labels per date and ~11 km cell on average), so weather is sourced from Open-Meteo.

## 2. Objectives and KPIs
| ID | Requirement |
|---|---|
| BR-01 | Load orders to a raw layer unchanged; reconcile to 43,739 rows |
| BR-02 | Attach Open-Meteo weather to each order at location cell + date + hour |
| BR-03 | On-time rate (on-time = `Delivery_Time` <= 160 min, the dataset P75; see A-01) |
| BR-04 | Average delivery time |
| BR-05 | Delay minutes by weather band (bands/thresholds in a dbt seed; delay = max(`Delivery_Time` - 160, 0), see A-07) |
| BR-06 | Flag high-risk location-days from the 7-day forecast |
| BR-07 | Quantify and handle invalid coordinates and nulls, with counts |
| BR-08 | Daily orchestrated pipeline with tests and public dbt docs |
| BR-09 | 2-page dashboard whose KPIs reconcile to SQL on the marts |

## 3. Scope
**In:** `amazon_delivery.csv` orders (2022); Open-Meteo historical backfill and daily forecast; dbt star schema; Looker Studio dashboard.
**Out:** real-time routing, machine learning, causal claims.

## 4. Dataset profile (from code run in Phase 0)
| Item | Result |
|---|---|
| Rows / columns | 43,739 / 16 |
| Grain / key | 1 row = 1 order; `Order_ID` unique (43,739) |
| Date range | 2022-02-11 to 2022-04-06 (55-day span, 44 distinct order dates); Feb 6,982 / Mar 30,658 / Apr 6,099 |
| `Delivery_Time` (min) | 10 to 270, mean 124.9, median 125, P75 160 |
| Valid location rows | 40,046 (both ends in India-range bounding box) |
| Location cells (valid rows) | 24 at 1 deg, 29 at 0.5 deg, 39 at 0.25 deg |

### Data quality findings
| # | Finding | Count |
|---|---|---:|
| 1 | Invalid store coordinates (0 or negative) | 3,693 |
| 2 | Drop coordinates outside bounding box | 3,505 |
| 3 | `Weather` null | 91 |
| 4 | `Traffic` literal `'NaN '`; all values have trailing spaces | 91 |
| 5 | `Order_Time` unparseable | 91 |
| 6 | Pickup clock time before order clock time (not row-checked) | 828 |
| 7 | `Agent_Rating` null / above 5 | 54 / 53 |
| 8 | `Agent_Age` under 18 | 38 |

## 5. Assumptions and open questions
| ID | Assumption / decision | Status |
|---|---|---|
| A-01 | No promised time exists; on-time = `Delivery_Time` <= 160 min (P75) | Accepted default |
| A-02 | 3,693 invalid-coordinate rows kept in raw/staging, flagged, excluded from weather analysis; no sign-flip guessing | Accepted default |
| A-03 | Locations are 0.5 deg grid cells named by coordinates (no city column) | Accepted default |
| A-04 | Timezone = local time of the coordinates; confirm Open-Meteo setting in Phase 2 | Accepted default |
| A-05 | In-file `Weather`/`Traffic` kept as reference only; weather bands come from Open-Meteo | Accepted default |
| A-06 | MIT licence; the 6 MB source CSV is committed under data/raw/ with the licence text so CI can run; credit in README |
| A-07 | Delay minutes = max(`Delivery_Time` - 160, 0), consistent with A-01 | Proposed, not yet confirmed |
| A-08 | Open-Meteo endpoints and parameters verified against official docs; variable availability probed on one cell (26.8959, 75.7947) | Resolved |
| A-09 | Kaggle description says "over 43,632 deliveries"; the file has 43,739 rows. BRD uses the file's count; the difference is unexplained | Noted |
| A-10 | Weather is keyed to the STORE location's 0.5 degree grid cell (drops are 1.5 to 21 km from stores) | Proposed |
| A-11 | Historical weather comes from the Historical Forecast API, not the archive: on the probe cell the archive returned no `visibility` (0 of 1,320 hours), while Historical Forecast returned all 8 variables for all 1,320 hours. Other cells are checked by the backfill row counts | Proposed |
| A-12 | Grocery is reported separately (26.5 min average, 100% on time); blended KPIs also shown | Proposed |
| A-13 | Phase 5 found no detectable weather effect; no band is marked adverse, so BR-06 flags stay at 0 | Accepted |
| A-14 | BigQuery sandbox limits: no DML, tables expire after 60 days, 10 GiB lifetime storage. Incremental model runs on DuckDB and is rebuilt as a table on BigQuery | Accepted |

## 6. Limitations (stated up front)
- Association only, not causation.
- Only about 7 weeks of orders (about 70% in March), so weather variety and seasonality are limited.
- Weather is matched to a grid cell, not the exact street.
- Forecast flags assume 2022 delivery patterns still roughly hold.

## 7. Requirements Traceability Matrix (v1)
| Req | Phase | Deliverable | Evidence | Status |
|---|---|---|---|---|
| BR-01 | 2 | Raw load script | raw = source = 43,739 rows; 3 re-runs unchanged (user-verified) | In progress |
| BR-02 | 2, 4 | Backfill script, intermediate join | Probe: 1,320 of 1,320 hours; backfill counts pending | In progress |
| BR-03 | 4, 5, 7 | Mart + dashboard card | SQL = dashboard | Not started |
| BR-04 | 4, 5, 7 | Mart + dashboard card | SQL = dashboard | Not started |
| BR-05 | 3, 4, 5 | Weather-band seed + query | Band totals reconcile to mart | Not started |
| BR-06 | 2, 4, 7 | Forecast pull + `fact_forecast_risk` | Thresholds documented | Not started |
| BR-07 | 0, 3 | Staging rules + tests | Counts in section 4 (profiling done) | In progress |
| BR-08 | 6 | GitHub Actions + dbt docs | Daily pipeline green on schedule and on a manual re-run with the same counts; CI green on 2 pull requests; docs live at https://nithin-krishna-molaganuru.github.io/weather-delivery-risk/ | Met |
| BR-09 | 7 | Looker Studio dashboard | KPI cards reconcile | Not started |
