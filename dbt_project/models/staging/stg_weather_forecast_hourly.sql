-- Staging: one row per grid cell per forecast hour per daily snapshot
-- (grain = cell_id + weather_date + weather_hour + load_date, exposed as forecast_key).
-- Same cleaning as the historical model. Phase 4 keeps the latest snapshot per hour.

with typed as (

    select
        concat(
            cast(cell_lat as {{ dbt.type_string() }}), '|', cast(cell_lon as {{ dbt.type_string() }})
        )                                                                  as cell_id,
        cell_lat,
        cell_lon,
        grid_lat,
        grid_lon,
        {{ dbt.safe_cast('substr(time, 1, 10)', 'date') }}                 as weather_date,
        {{ dbt.safe_cast('substr(time, 12, 2)', dbt.type_int()) }}         as weather_hour,
        temperature_2m                                                     as temperature_c,
        precipitation                                                      as precipitation_mm,
        rain                                                               as rain_mm,
        {{ dbt.safe_cast('weather_code', dbt.type_int()) }}                as weather_code,
        visibility                                                         as visibility_m,
        cloud_cover                                                        as cloud_cover_pct,
        wind_speed_10m                                                     as wind_speed_kmh,
        wind_gusts_10m                                                     as wind_gusts_kmh,
        load_date,
        loaded_at
    from {{ source('raw', 'weather_forecast_hourly') }}

)

select
    concat(cell_id, '|', cast(weather_date as {{ dbt.type_string() }}), '|',
           cast(weather_hour as {{ dbt.type_string() }}), '|',
           cast(load_date as {{ dbt.type_string() }}))                     as forecast_key,
    *
from typed
