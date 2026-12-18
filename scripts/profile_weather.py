"""Read-only profile of the staged weather data, used to choose weather-band thresholds (Phase 4).

Nothing is written. Run after `dbt build --select staging`, from the repo root:
    python scripts/profile_weather.py
"""
import duckdb
import pandas as pd

DB = "data/dev.duckdb"
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)
pd.set_option("display.max_rows", 100)

con = duckdb.connect(DB, read_only=True)


def show(title, sql):
    print(f"\n=== {title} ===")
    print(con.execute(sql).df().to_string(index=False))


show("1. Orders that can be matched to weather (cell + date + hour)", """
    select count(*)                                              as orders_total,
           count(*) filter (where o.is_valid_location)           as valid_location,
           count(*) filter (where o.is_valid_location and o.order_hour is not null) as joinable,
           count(w.weather_key)                                  as joined_to_weather
    from staging.stg_delivery_orders o
    left join staging.stg_weather_hourly_historical w
           on w.cell_id = o.cell_id and w.weather_date = o.order_date and w.weather_hour = o.order_hour
""")

show("2. weather_code at order hours (orders per code)", """
    select w.weather_code, count(*) as orders, round(100.0 * count(*) / sum(count(*)) over (), 2) as pct_orders
    from staging.stg_delivery_orders o
    join staging.stg_weather_hourly_historical w
      on w.cell_id = o.cell_id and w.weather_date = o.order_date and w.weather_hour = o.order_hour
    group by 1 order by 2 desc
""")

show("3. Precipitation (mm per hour) at order hours", """
    select count(*) as orders,
           round(100.0 * count(*) filter (where w.precipitation_mm > 0) / count(*), 2) as pct_with_precip,
           round(quantile_cont(w.precipitation_mm, 0.50) filter (where w.precipitation_mm > 0), 2) as p50_when_wet,
           round(quantile_cont(w.precipitation_mm, 0.90) filter (where w.precipitation_mm > 0), 2) as p90_when_wet,
           round(quantile_cont(w.precipitation_mm, 0.99) filter (where w.precipitation_mm > 0), 2) as p99_when_wet,
           round(max(w.precipitation_mm), 2) as max_mm
    from staging.stg_delivery_orders o
    join staging.stg_weather_hourly_historical w
      on w.cell_id = o.cell_id and w.weather_date = o.order_date and w.weather_hour = o.order_hour
""")

show("4. Temperature (C), visibility (m), gusts (km/h) at order hours", """
    select round(quantile_cont(w.temperature_c, 0.50), 1) as temp_p50,
           round(quantile_cont(w.temperature_c, 0.90), 1) as temp_p90,
           round(quantile_cont(w.temperature_c, 0.99), 1) as temp_p99,
           round(max(w.temperature_c), 1)                 as temp_max,
           round(min(w.visibility_m), 0)                  as vis_min,
           round(quantile_cont(w.visibility_m, 0.05), 0)  as vis_p05,
           count(*) filter (where w.visibility_m < 1000)  as orders_vis_lt_1000m,
           count(*) filter (where w.visibility_m < 5000)  as orders_vis_lt_5000m,
           round(quantile_cont(w.wind_gusts_kmh, 0.95), 1) as gust_p95,
           round(max(w.wind_gusts_kmh), 1)                as gust_max
    from staging.stg_delivery_orders o
    join staging.stg_weather_hourly_historical w
      on w.cell_id = o.cell_id and w.weather_date = o.order_date and w.weather_hour = o.order_hour
""")
con.close()
