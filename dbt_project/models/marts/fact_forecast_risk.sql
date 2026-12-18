-- Fact: one row per grid cell per forecast day, built from the LATEST forecast snapshot only.
-- risk_flag = 1 when at least one forecast hour falls in a band marked is_adverse in the
-- weather_band_rules seed. That seed column is set from the Phase 5 historical delay analysis,
-- so until then every flag is 0 (nothing has been proven risky yet).

with latest as (

    select *
    from {{ ref('int_forecast_hourly_banded') }}
    where load_date = (select max(load_date) from {{ ref('int_forecast_hourly_banded') }})

)

select
    concat(l.cell_id, '|', cast(l.weather_date as {{ dbt.type_string() }})) as forecast_risk_key,
    l.cell_id,
    l.weather_date,
    l.load_date,
    count(*)                                              as forecast_hours,
    sum(case when b.is_adverse then 1 else 0 end)         as adverse_hours,
    max(case when b.is_adverse then 1 else 0 end)         as risk_flag,
    max(l.precipitation_mm)                               as max_precip_mm,
    max(l.temperature_c)                                  as max_temp_c,
    min(l.visibility_m)                                   as min_visibility_m,
    max(l.wind_gusts_kmh)                                 as max_gust_kmh
from latest as l
join {{ ref('dim_weather_band') }} as b
  on b.weather_band = l.weather_band
group by l.cell_id, l.weather_date, l.load_date
