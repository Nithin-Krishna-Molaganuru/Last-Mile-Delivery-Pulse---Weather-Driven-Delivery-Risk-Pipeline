-- Fact: one row per delivery order (grain = order_id). Star-schema keys: order_date, cell_id, weather_band.
-- On-time rule and delay minutes use the threshold in dbt_project.yml vars (BRD A-01 and A-07).

select
    order_id,
    order_date,
    order_hour,
    coalesce(cell_id, 'unknown')                         as cell_id,
    coalesce(weather_band, 'no_weather_match')           as weather_band,

    delivery_time_min,
    case when delivery_time_min <= {{ var('on_time_threshold_min') }} then 1 else 0 end   as is_on_time,
    greatest(delivery_time_min - {{ var('on_time_threshold_min') }}, 0)                  as delay_minutes,
    order_to_pickup_min,

    is_valid_location,
    has_weather_match,
    weather_code,
    temperature_c,
    precipitation_mm,
    visibility_m,
    cloud_cover_pct,
    wind_speed_kmh,
    wind_gusts_kmh,

    -- in-file labels, reference only (see BRD A-05)
    weather_reported,
    traffic_reported,
    vehicle,
    area,
    category
from {{ ref('int_deliveries_weather') }}
