# Assumptions, data-quality findings and limitations

## 1. Assumptions log
| ID | Assumption or decision | Status |
|---|---|---|
| A-01 | No promised delivery time exists, so on time means a delivery time of 160 minutes or less (the 75th percentile) | Accepted |
| A-02 | The 3,693 orders with invalid store coordinates are kept and flagged but excluded from weather analysis; no sign-flip guessing | Accepted |
| A-03 | Locations are 0.5 degree grid cells named by coordinates, because the file has no city column | Accepted |
| A-04 | Order times are local time; weather is requested in the Asia/Kolkata timezone | Accepted |
| A-05 | The in-file Weather and Traffic labels are reference only; weather bands come from Open-Meteo | Accepted |
| A-06 | The dataset's Kaggle page lists an MIT licence; the 6 MB CSV is committed with its licence note so CI can run | Resolved |
| A-07 | Delay minutes = delivery time minus 160, floored at 0. A signed version was not built | Accepted as built |
| A-08 | Open-Meteo endpoints, parameters and limits were checked against the official docs; variables were probed on one cell and then confirmed by the full backfill | Resolved |
| A-09 | The Kaggle description says "over 43,632 deliveries"; the file has 43,739 rows. The file's count is used and the difference is unexplained | Noted |
| A-10 | Weather is keyed to the store's grid cell (drops are 1.5 to 21 km from stores) | Accepted |
| A-11 | Historical weather comes from the Historical Forecast API because the archive endpoint returned no visibility for the probe cell | Accepted |
| A-12 | Grocery is reported separately from other categories | Accepted |
| A-13 | No weather band showed a delay effect, so none is marked adverse and forecast flags stay at 0 | Accepted |
| A-14 | BigQuery sandbox limits: no DML or streaming, tables expire after 60 days, 10 GiB lifetime storage. Raw data is loaded with load jobs, everything is rebuilt daily, and the incremental model is a table on BigQuery | Accepted |
| A-15 | Open-Meteo's 2022 values changed slightly between pulls (hours at 38 C or more: 839 vs 885; extreme-heat orders 769 vs 824). The pipeline now loads a frozen snapshot (`data/raw/weather_hourly_historical_snapshot.csv`, pulled on 2026-12-16) instead of re-pulling; results match Phase 5 again | Resolved |

## 2. Data-quality findings
| Finding | Count | Handling |
|---|---:|---|
| Invalid store coordinates (0 or negative) | 3,693 | Flagged, kept, excluded from weather analysis |
| Drop coordinates outside the India bounding box | 3,505 | Flagged with the location flag |
| Weather and traffic placeholder `NaN` text | 91 | Converted to NULL in staging |
| Order time missing | 91 | Order hour NULL; 49 of these have a valid location but cannot be matched to an hour |
| Pickup clock time earlier than order clock time | 828 | Confirmed midnight crossovers (adding 24 hours gives 5 to 15 minutes); handled |
| Agent rating missing / above 5 | 54 / 53 | Kept, flagged |
| Agent age under 18 | 38 | Kept, flagged |
| Calendar days without orders | 11 | Reported; trends show gaps |

## 3. Limitations
- **Association, not causation.** The data shows relationships in one period only.
- **Short, dry period.** About 7 weeks, with 1.33% of order hours wet (maximum 3.4 mm per hour) and no fog or heavy-rain hours at order times. The result says nothing about monsoon or heavy-rain conditions.
- **Coarse weather.** Weather is modelled data matched to a 0.5 degree cell (about 55 km), not station readings at the street.
- **Unmatched orders are not random.** The 3,742 orders without weather run about 2.3 minutes faster than clear-weather orders (interval +/-1.73), so excluding them could bias weather results slightly.
- **Unexplained patterns.** Order volume alternates between higher-volume days (about 1,080 to 1,140 orders) and lower-volume days (about 905 to 970), and the daily delivery-time chart zigzags with it. The cause is unknown and should be understood before relying on the weekday result.
- **In-file labels.** The Traffic label is associated with 13.25% of variation and the Weather label with 4.72%, but their origin is unknown and the Weather label does not match measured weather.
- **Forecast season.** The forecast is for December; the history is February to April. Thresholds would not transfer without a longer history.
- **Sandbox constraints.** BigQuery tables expire after 60 days (rebuilt daily). If the daily pipeline stops for more than 60 days, the dashboard tables disappear. Scheduled workflows in a public repo are disabled after 60 days without repository activity.
- **Dataset provenance.** The data's collection method is not documented.

## 4. Open items
1. Investigate the alternating-day pattern before acting on weekday differences.
2. Add the public dashboard link to the README.
