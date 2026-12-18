-- Dimension: one row per weather band, with the rule that defines it and a sort order.
-- Adds one extra band for orders that could not be matched to weather.

select
    band_name       as weather_band,
    priority        as sort_order,
    precip_min_mm,
    temp_min_c,
    visibility_max_m,
    is_adverse,
    description
from {{ ref('weather_band_rules') }}

union all

select
    'no_weather_match',
    99,
    cast(null as {{ dbt.type_float() }}),
    cast(null as {{ dbt.type_float() }}),
    cast(null as {{ dbt.type_float() }}),
    false,
    'Order could not be matched to weather (invalid location or missing order time).'
