-- Singular test: returns every order whose delivery time is zero or negative. Must return no rows.
select order_id, delivery_time_min
from {{ ref('fact_deliveries') }}
where delivery_time_min <= 0
