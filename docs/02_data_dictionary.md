# Data dictionary

Project: Weather-Driven Delivery Risk. Layers: `raw` (loaded unchanged), `staging` (cleaned), `intermediate` (joined),
`marts` (reporting star schema), `reference` (seed). Column descriptions for models come from the dbt YAML files, so this
page and the dbt docs site always agree.

## 1. Raw layer (written by the Python scripts, never edited by dbt)

### raw.delivery_orders (43,739 rows; grain = 1 order; every column stored as text)
| Column | Meaning |
|---|---|
| Order_ID | Order identifier (unique) |
| Agent_Age | Delivery agent age in years |
| Agent_Rating | Delivery agent rating |
| Store_Latitude, Store_Longitude | Store coordinates (3,693 rows invalid: 0 or negative) |
| Drop_Latitude, Drop_Longitude | Drop-off coordinates |
| Order_Date | Order date (2022-02-11 to 2022-04-06) |
| Order_Time, Pickup_Time | Clock times as HH:MM:SS text; 91 order times are the placeholder `NaN` |
| Weather, Traffic | Labels stored in the source file (reference only; unreliable) |
| Vehicle, Area, Category | Vehicle type, area type, product category |
| Delivery_Time | Delivery time in minutes (the outcome measure) |

### raw.weather_hourly_historical (38,280 rows; grain = grid cell x hour; 29 cells x 1,320 hours)
Columns: `cell_lat`, `cell_lon` (requested 0.5 degree cell centre), `grid_lat`, `grid_lon` (model grid cell the API used), `time` (local time text),
`temperature_2m`, `precipitation`, `rain`, `weather_code`, `visibility`, `cloud_cover`, `wind_speed_10m`, `wind_gusts_10m`, `source`, `loaded_at` (UTC).
Primary key: (cell_lat, cell_lon, time). Source: Open-Meteo historical-forecast API, frozen as `data/raw/weather_hourly_historical_snapshot.csv` and loaded by `load_weather_snapshot.py`.

### raw.weather_forecast_hourly (4,872 rows per daily snapshot; grain = grid cell x hour x load_date)
Same weather columns, plus `load_date` and `loaded_at`. Primary key: (cell_lat, cell_lon, time, load_date). Source: Open-Meteo forecast API (7 days).


## 2. Staging models (schema `staging`)

### stg_delivery_orders
One row per delivery order. Cleaned and typed from raw.delivery_orders. No rows are dropped.

| Column | Description | Tests |
|---|---|---|
| `order_id` | Order identifier from the source file. | unique, not_null |
| `order_date` | Order date (cast from text). | not_null |
| `order_hour` | Hour of the order time, 0 to 23. NULL when the order time is missing. | accepted_values |
| `order_time_text` | Order time as HH:MM:SS text. NULL when the source had the 'NaN' placeholder. |  |
| `pickup_time_text` | Pickup time as HH:MM:SS text. |  |
| `order_to_pickup_min` | Minutes from order to pickup. 24 hours are added when the pickup clock time is after midnight. |  |
| `pickup_crossed_midnight` | True when the pickup clock time is earlier than the order clock time. |  |
| `delivery_time_min` | Delivery time in minutes (the outcome measure). | not_null |
| `store_lat` | Store latitude. 0 or negative values are invalid and are kept as-is; see is_valid_location. |  |
| `store_lon` | Store longitude. |  |
| `drop_lat` | Drop-off latitude. |  |
| `drop_lon` | Drop-off longitude. |  |
| `is_valid_location` | True when store and drop coordinates are both inside the bounding box set in dbt_project.yml. | not_null |
| `cell_lat` | Latitude of the 0.5 degree weather grid cell of the store. NULL when coordinates are invalid. |  |
| `cell_lon` | Longitude of the weather grid cell of the store. NULL when coordinates are invalid. |  |
| `cell_id` | Cell key 'lat|lon'. NULL for invalid locations. Joins to the weather models. | relationships |
| `agent_age` | Delivery agent age in years. |  |
| `agent_rating` | Delivery agent rating. NULL when missing. |  |
| `is_agent_under_18` | Data-quality flag: agent age below 18. Values are kept. |  |
| `is_agent_rating_over_5` | Data-quality flag: rating above 5. Values are kept. |  |
| `weather_reported` | Weather label stored in the source file. Reference only; unreliable (BRD A-05). | accepted_values |
| `traffic_reported` | Traffic label stored in the source file. Reference only. | accepted_values |
| `vehicle` | Delivery vehicle type. | accepted_values |
| `area` | Area type. 'Metropolitian' is spelled that way in the source and is kept as-is. | accepted_values |
| `category` | Product category. | accepted_values |

### stg_weather_hourly_historical
One row per grid cell per hour of historical weather (Open-Meteo historical-forecast API).

| Column | Description | Tests |
|---|---|---|
| `weather_key` | cell_id + weather_date + weather_hour. | unique, not_null |
| `cell_id` | Cell key 'lat|lon'. | not_null |
| `cell_lat` | Requested grid cell latitude. |  |
| `cell_lon` | Requested grid cell longitude. |  |
| `grid_lat` | Latitude of the model grid cell the API used. |  |
| `grid_lon` | Longitude of the model grid cell the API used. |  |
| `weather_date` | Local date (Asia/Kolkata). | not_null |
| `weather_hour` | Local hour, 0 to 23. | not_null, accepted_values |
| `temperature_c` | Air temperature at 2 m, degrees C. |  |
| `precipitation_mm` | Precipitation in the preceding hour, mm. |  |
| `rain_mm` | Rain in the preceding hour, mm. |  |
| `weather_code` | WMO weather code. | not_null |
| `visibility_m` | Visibility in metres. |  |
| `cloud_cover_pct` | Total cloud cover, percent. |  |
| `wind_speed_kmh` | Wind speed at 10 m, km/h. |  |
| `wind_gusts_kmh` | Wind gusts at 10 m, km/h. |  |
| `source` | Which API produced the row. |  |
| `loaded_at` | UTC time the row was loaded. |  |

### stg_weather_forecast_hourly
One row per grid cell per forecast hour per daily snapshot (Open-Meteo forecast API).

| Column | Description | Tests |
|---|---|---|
| `forecast_key` | cell_id + weather_date + weather_hour + load_date. | unique, not_null |
| `cell_id` | Cell key 'lat|lon'. | not_null, relationships |
| `cell_lat` | Requested grid cell latitude. |  |
| `cell_lon` | Requested grid cell longitude. |  |
| `grid_lat` | Latitude of the model grid cell the API used. |  |
| `grid_lon` | Longitude of the model grid cell the API used. |  |
| `weather_date` | Forecast local date (Asia/Kolkata). | not_null |
| `weather_hour` | Forecast local hour, 0 to 23. | not_null, accepted_values |
| `temperature_c` | Forecast air temperature at 2 m, degrees C. |  |
| `precipitation_mm` | Forecast precipitation in the preceding hour, mm. |  |
| `rain_mm` | Forecast rain in the preceding hour, mm. |  |
| `weather_code` | WMO weather code. | not_null |
| `visibility_m` | Forecast visibility in metres. |  |
| `cloud_cover_pct` | Forecast total cloud cover, percent. |  |
| `wind_speed_kmh` | Forecast wind speed at 10 m, km/h. |  |
| `wind_gusts_kmh` | Forecast wind gusts at 10 m, km/h. |  |
| `load_date` | UTC date of the daily pull that produced this snapshot. | not_null |
| `loaded_at` | UTC time of the pull. |  |


## 3. Intermediate models (schema `intermediate`)

### int_weather_hourly_banded
Historical weather hours with a weather band. Same grain as staging.

| Column | Description | Tests |
|---|---|---|
| `weather_key` | cell_id + weather_date + weather_hour. | unique, not_null |
| `weather_band` | Band from the weather_band_rules seed. | not_null |

### int_forecast_hourly_banded
Incremental. Forecast hours with a weather band, one row per cell, hour and daily snapshot.

| Column | Description | Tests |
|---|---|---|
| `forecast_key` | cell_id + weather_date + weather_hour + load_date. | unique, not_null |
| `weather_band` | Band from the weather_band_rules seed. | not_null |

### int_deliveries_weather
One row per order with matched weather. Orders without a match keep NULL weather columns.

| Column | Description | Tests |
|---|---|---|
| `order_id` | Order identifier. | unique, not_null |


## 4. Marts (schema `marts`, read by the dashboard)

### dim_weather_band
One row per weather band, defined by the weather_band_rules seed, plus a no_weather_match row.

| Column | Description | Tests |
|---|---|---|
| `weather_band` | Band label (primary key). | unique, not_null |
| `sort_order` | Display order. |  |
| `precip_min_mm` | Precipitation threshold of the rule. |  |
| `temp_min_c` | Temperature threshold of the rule. |  |
| `visibility_max_m` | Visibility threshold of the rule. |  |
| `is_adverse` | Whether the forecast risk model counts this band as adverse. |  |
| `description` | Meaning and how the threshold was chosen. |  |

### dim_location
One row per 0.5 degree weather grid cell, plus an unknown row.

| Column | Description | Tests |
|---|---|---|
| `cell_id` | Cell key 'lat|lon' (primary key). | unique, not_null |
| `cell_lat` | Cell centre latitude. |  |
| `cell_lon` | Cell centre longitude. |  |
| `grid_lat` | Latitude of the model grid cell the API used. |  |
| `grid_lon` | Longitude of the model grid cell the API used. |  |
| `cell_label` | Readable label for dashboards. |  |

### dim_date
One row per calendar day, 2022 to 2027.

| Column | Description | Tests |
|---|---|---|
| `date_day` | Calendar date (primary key). | unique, not_null |
| `year` | Year. |  |
| `month` | Month number. |  |
| `iso_day_of_week` | 1 = Monday to 7 = Sunday. |  |
| `day_name` | Weekday name. |  |
| `is_weekend` | True on Saturday and Sunday. |  |

### fact_deliveries
One row per delivery order. Orders without matched weather use weather_band no_weather_match.

| Column | Description | Tests |
|---|---|---|
| `order_id` | Order identifier (primary key). | unique, not_null |
| `order_date` | Order date. | not_null, relationships |
| `order_hour` | Hour of the order, 0 to 23. NULL when the order time is missing. |  |
| `cell_id` | Weather grid cell of the store; 'unknown' when coordinates are invalid. | not_null, relationships |
| `weather_band` | Band of the weather at the order hour. | not_null, relationships |
| `delivery_time_min` | Delivery time in minutes. | not_null |
| `is_on_time` | 1 when delivery_time_min is at most the on-time threshold (160), else 0. | accepted_values |
| `delay_minutes` | Minutes beyond the on-time threshold, floored at 0. | not_negative |
| `order_to_pickup_min` | Minutes from order to pickup. |  |
| `is_valid_location` | False when store or drop coordinates are invalid. |  |
| `has_weather_match` | True when weather was matched to the order. |  |
| `weather_code` | WMO weather code at the order hour. |  |
| `temperature_c` | Temperature at the order hour, degrees C. |  |
| `precipitation_mm` | Precipitation in the order hour, mm. |  |
| `visibility_m` | Visibility at the order hour, metres. |  |
| `cloud_cover_pct` | Cloud cover at the order hour, percent. |  |
| `wind_speed_kmh` | Wind speed at the order hour, km/h. |  |
| `wind_gusts_kmh` | Wind gusts at the order hour, km/h. |  |
| `weather_reported` | In-file weather label. Reference only. |  |
| `traffic_reported` | In-file traffic label. Reference only. |  |
| `vehicle` | Delivery vehicle type. |  |
| `area` | Area type. |  |
| `category` | Product category. |  |

### fact_forecast_risk
One row per grid cell per forecast day from the latest forecast snapshot.

| Column | Description | Tests |
|---|---|---|
| `forecast_risk_key` | cell_id + weather_date. | unique, not_null |
| `cell_id` | Weather grid cell. | not_null, relationships |
| `weather_date` | Forecast date. | not_null, relationships |
| `load_date` | Date of the forecast snapshot used. |  |
| `forecast_hours` | Forecast hours counted for the day. |  |
| `adverse_hours` | Hours in a band marked is_adverse. |  |
| `risk_flag` | 1 when at least one hour is adverse. | accepted_values |
| `max_precip_mm` | Highest hourly precipitation forecast. |  |
| `max_temp_c` | Highest forecast temperature. |  |
| `min_visibility_m` | Lowest forecast visibility. |  |
| `max_gust_kmh` | Highest forecast wind gust. |  |


## 5. Seed (schema `reference`)

### weather_band_rules
Rules that turn one hour of weather into a weather band. Rules are tried in priority order and the first match wins. A blank threshold means that condition is not used. is_adverse marks bands the forecast risk model treats as risky; it stays false until the Phase 5 delay analysis decides it.

| Column | Description | Tests |
|---|---|---|
| `priority` | Order in which rules are tried (1 first). | unique, not_null |
| `band_name` | Weather band label. | unique, not_null |
| `precip_min_mm` | Rule matches when precipitation is at least this many mm in the hour. |  |
| `temp_min_c` | Rule matches when temperature is at least this many degrees C. |  |
| `visibility_max_m` | Rule matches when visibility is below this many metres. |  |
| `is_adverse` | True when the forecast risk model counts this band as adverse. | not_null |
| `description` | Plain-English meaning and how the threshold was chosen. |  |


## 6. Key definitions (identical in dbt and in the dashboard)
| Term | Definition |
|---|---|
| On time | `delivery_time_min <= 160` (160 is the 75th percentile of delivery time; assumption A-01) |
| Delay minutes | `greatest(delivery_time_min - 160, 0)` (floored at 0, so early deliveries do not offset late ones) |
| On-time rate | `sum(is_on_time) / count(*)` |
| Weather band | First matching rule in `weather_band_rules` for the hour of the order at the store's grid cell: fog, heavy_rain, rain, extreme_heat, clear |
| Grid cell | Store latitude and longitude rounded to the nearest 0.5 degree |
| no_weather_match | Order with invalid coordinates (3,693) or no order time (49) |
