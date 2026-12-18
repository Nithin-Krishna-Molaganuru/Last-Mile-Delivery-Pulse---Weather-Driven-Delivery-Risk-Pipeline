-- Dimension: one row per 0.5 degree weather grid cell, plus an 'unknown' row for orders
-- with invalid coordinates.

select
    cell_id,
    cell_lat,
    cell_lon,
    min(grid_lat) as grid_lat,
    min(grid_lon) as grid_lon,
    concat(cast(cell_lat as {{ dbt.type_string() }}), 'N ', cast(cell_lon as {{ dbt.type_string() }}), 'E') as cell_label
from {{ ref('stg_weather_hourly_historical') }}
group by cell_id, cell_lat, cell_lon

union all

select
    'unknown',
    cast(null as {{ dbt.type_float() }}),
    cast(null as {{ dbt.type_float() }}),
    cast(null as {{ dbt.type_float() }}),
    cast(null as {{ dbt.type_float() }}),
    'Unknown location'
