-- Singular test: every order with a valid location and an order time must have matched weather.
-- Returns the orders that do not. Must return no rows.
select order_id, order_date, order_hour, cell_id
from {{ ref('fact_deliveries') }}
where is_valid_location
  and order_hour is not null
  and not has_weather_match
