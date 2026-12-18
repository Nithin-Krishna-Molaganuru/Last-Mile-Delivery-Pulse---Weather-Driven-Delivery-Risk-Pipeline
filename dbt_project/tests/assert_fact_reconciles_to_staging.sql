-- Singular test: the fact table must have exactly the staging order count and delivery-minutes total
-- (no lost or duplicated orders after the weather join). Returns a row only when they differ.
with fact as (
    select count(*) as n, sum(delivery_time_min) as minutes from {{ ref('fact_deliveries') }}
),
stg as (
    select count(*) as n, sum(delivery_time_min) as minutes from {{ ref('stg_delivery_orders') }}
)
select fact.n as fact_rows, stg.n as staging_rows, fact.minutes as fact_minutes, stg.minutes as staging_minutes
from fact cross join stg
where fact.n <> stg.n or fact.minutes <> stg.minutes
