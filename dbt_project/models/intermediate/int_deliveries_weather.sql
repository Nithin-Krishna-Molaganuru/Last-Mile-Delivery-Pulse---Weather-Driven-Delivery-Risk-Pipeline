-- One row per order (grain = order_id) with the weather of the store's grid cell at the order hour.
--
-- Fan-out protection: the weather side is unique per cell + date + hour (tested on
-- weather_key), so each order matches at most ONE weather row. It is a LEFT JOIN, so orders
-- with an invalid location or no order time stay in the result with no weather.
-- A singular test checks that the row count and the delivery-minutes total equal staging.

select
    o.*,
    w.weather_key,
    w.weather_band,
    w.weather_code,
    w.temperature_c,
    w.precipitation_mm,
    w.visibility_m,
    w.cloud_cover_pct,
    w.wind_speed_kmh,
    w.wind_gusts_kmh,
    (w.weather_key is not null) as has_weather_match
from {{ ref('stg_delivery_orders') }} as o
left join {{ ref('int_weather_hourly_banded') }} as w
       on w.cell_id      = o.cell_id
      and w.weather_date = o.order_date
      and w.weather_hour = o.order_hour
