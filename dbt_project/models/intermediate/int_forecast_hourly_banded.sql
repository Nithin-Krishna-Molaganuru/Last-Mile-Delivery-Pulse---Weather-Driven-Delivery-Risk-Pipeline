-- INCREMENTAL model: forecast hours with their weather band.
--
-- Why incremental: the raw forecast table grows by one snapshot (about 4,900 rows) every day.
-- Re-banding every old snapshot on each run would waste time and warehouse cost, so after the
-- first build only the newest snapshot is processed.
--
-- Why ">=" and not ">": the daily pull replaces same-day rows if it is re-run, and unique_key makes
-- dbt delete and re-insert the matching rows, so a same-day re-run updates instead of duplicating.
{{ config(materialized=('table' if target.type == 'bigquery' else 'incremental'), unique_key='forecast_key') }}

with src as (

    select * from {{ ref('stg_weather_forecast_hourly') }}
    {% if is_incremental() %}
    where load_date >= (select max(load_date) from {{ this }})
    {% endif %}

)

{{ assign_weather_band('src', 'forecast_key') }}
