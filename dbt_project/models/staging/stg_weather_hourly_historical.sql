-- Staging: one row per grid cell per hour of historical weather
-- (grain = cell_id + weather_date + weather_hour, exposed as weather_key).
-- Renames columns with units, splits the time text into date and hour, casts types.

with typed as (

    select
        concat(
            cast(cell_lat as {{ dbt.type_string() }}), '|', cast(cell_lon as {{ dbt.type_string() }})
        )                                                                  as cell_id,
        cell_lat,
        cell_lon,
        grid_lat,                   -- grid cell the API actually used (can be a few km away)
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
        source,
        loaded_at
    from {{ source('raw', 'weather_hourly_historical') }}

)

select
    concat(cell_id, '|', cast(weather_date as {{ dbt.type_string() }}), '|',
           cast(weather_hour as {{ dbt.type_string() }}))                  as weather_key,
    *
from typed
