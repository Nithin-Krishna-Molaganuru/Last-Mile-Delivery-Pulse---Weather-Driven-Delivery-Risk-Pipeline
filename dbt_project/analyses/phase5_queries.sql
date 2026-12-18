-- Phase 5 analysis queries (DuckDB dialect). Each block starts with a "-- Q" title line and holds one statement.
-- All numbers come from the marts layer. Association only, not causation.

-- Q1 Baseline KPIs (BR-03, BR-04)
select count(*)                                          as orders,
       sum(delivery_time_min)                            as total_delivery_min,
       round(avg(delivery_time_min), 1)                  as avg_delivery_min,
       round(quantile_cont(delivery_time_min, 0.5), 0)   as median_delivery_min,
       round(stddev_samp(delivery_time_min), 1)          as std_delivery_min,
       round(100.0 * sum(is_on_time) / count(*), 2)      as on_time_pct,
       round(avg(delay_minutes), 2)                      as avg_delay_min
from marts.fact_deliveries;

-- Q2 Delivery time by weather band, with the gap to "clear" and a 95% interval (BR-05)
with b as (
    select weather_band,
           count(*)                           as n,
           sum(delivery_time_min)             as total_min,
           avg(delivery_time_min)             as mean_min,
           var_samp(delivery_time_min)        as var_min,
           100.0 * sum(is_on_time) / count(*) as on_time_pct,
           avg(delay_minutes)                 as avg_delay
    from marts.fact_deliveries
    group by 1
),
c as (select mean_min as m0, var_min as v0, n as n0 from b where weather_band = 'clear')
select b.weather_band, b.n, b.total_min,
       round(b.mean_min, 1)      as avg_delivery_min,
       round(b.on_time_pct, 2)   as on_time_pct,
       round(b.avg_delay, 2)     as avg_delay_min,
       case when b.weather_band = 'clear' then null else round(b.mean_min - c.m0, 2) end as diff_vs_clear_min,
       case when b.weather_band = 'clear' then null
            else round(1.96 * sqrt(b.var_min / b.n + c.v0 / c.n0), 2) end                as ci95_halfwidth_min
from b cross join c
order by b.n desc;

-- Q3 Delivery time percentiles by weather band
select weather_band, count(*) as n,
       round(quantile_cont(delivery_time_min, 0.50), 0) as p50,
       round(quantile_cont(delivery_time_min, 0.75), 0) as p75,
       round(quantile_cont(delivery_time_min, 0.90), 0) as p90,
       round(quantile_cont(delivery_time_min, 0.95), 0) as p95,
       max(delivery_time_min)                           as max_min
from marts.fact_deliveries
group by 1
order by n desc;

-- Q4 Worst location-days: store grid cell + date with at least 20 orders, highest average delivery time
select l.cell_label, f.order_date, count(*) as orders,
       round(avg(f.delivery_time_min), 1)              as avg_delivery_min,
       round(100.0 * sum(f.is_on_time) / count(*), 1)  as on_time_pct,
       round(max(f.temperature_c), 1)                  as max_temp_c,
       round(max(f.precipitation_mm), 1)               as max_precip_mm
from marts.fact_deliveries f
join marts.dim_location l on l.cell_id = f.cell_id
where f.cell_id <> 'unknown'
group by l.cell_label, f.order_date
having count(*) >= 20
order by avg_delivery_min desc
limit 15;

-- Q5 Rolling 7-day average delivery time and delay, over every calendar day in the order range
with daily as (
    select d.date_day,
           count(f.order_id)                       as n,
           coalesce(sum(f.delivery_time_min), 0)   as min_sum,
           coalesce(sum(f.delay_minutes), 0)       as delay_sum
    from marts.dim_date d
    left join marts.fact_deliveries f on f.order_date = d.date_day
    where d.date_day between (select min(order_date) from marts.fact_deliveries)
                         and (select max(order_date) from marts.fact_deliveries)
    group by 1
)
select date_day, n as orders_that_day,
       round(sum(min_sum)   over w * 1.0 / nullif(sum(n) over w, 0), 1) as rolling7_avg_delivery_min,
       round(sum(delay_sum) over w * 1.0 / nullif(sum(n) over w, 0), 2) as rolling7_avg_delay_min
from daily
window w as (order by date_day rows between 6 preceding and current row)
order by date_day;

-- Q6 Weekday effect
select d.iso_day_of_week, d.day_name, count(*) as orders,
       round(avg(f.delivery_time_min), 1)              as avg_delivery_min,
       round(100.0 * sum(f.is_on_time) / count(*), 2)  as on_time_pct
from marts.fact_deliveries f
join marts.dim_date d on d.date_day = f.order_date
group by 1, 2
order by 1;

-- Q7 Order-hour effect
select order_hour, count(*) as orders,
       round(avg(delivery_time_min), 1)                as avg_delivery_min,
       round(100.0 * sum(is_on_time) / count(*), 2)    as on_time_pct
from marts.fact_deliveries
group by 1
order by 1;

-- Q8a Temperature bins at the order hour (orders with matched weather)
select case when temperature_c < 25 then '1. under 25 C'
            when temperature_c < 30 then '2. 25-30 C'
            when temperature_c < 35 then '3. 30-35 C'
            when temperature_c < 38 then '4. 35-38 C'
            else                         '5. 38 C and above' end as temp_bin,
       count(*) as orders,
       round(avg(delivery_time_min), 1)             as avg_delivery_min,
       round(100.0 * sum(is_on_time) / count(*), 2) as on_time_pct
from marts.fact_deliveries
where has_weather_match
group by 1
order by 1;

-- Q8b Correlation of delivery time with each weather measure (orders with matched weather)
select count(*) as orders,
       round(corr(temperature_c,    delivery_time_min), 3) as corr_temperature,
       round(corr(precipitation_mm, delivery_time_min), 3) as corr_precipitation,
       round(corr(wind_gusts_kmh,   delivery_time_min), 3) as corr_wind_gusts,
       round(corr(cloud_cover_pct,  delivery_time_min), 3) as corr_cloud_cover,
       round(corr(visibility_m,     delivery_time_min), 3) as corr_visibility
from marts.fact_deliveries
where has_weather_match;

-- Q9 Share of the variation in delivery time associated with each factor (between-group sum of squares / total)
with base as (
    select f.delivery_time_min as x, f.weather_band, f.traffic_reported, f.weather_reported,
           f.vehicle, f.area, f.category, f.order_hour, d.day_name
    from marts.fact_deliveries f
    join marts.dim_date d on d.date_day = f.order_date
),
g as (select avg(x) as mu from base),
t as (select sum((x - mu) * (x - mu)) as ss_total from base cross join g),
long as (
    select 'Open-Meteo weather band' as factor, weather_band as grp, x from base
    union all select 'In-file traffic label',  coalesce(traffic_reported, '(missing)'), x from base
    union all select 'In-file weather label',  coalesce(weather_reported, '(missing)'), x from base
    union all select 'Vehicle',                vehicle, x from base
    union all select 'Area type',              area, x from base
    union all select 'Product category',       category, x from base
    union all select 'Order hour',             coalesce(cast(order_hour as varchar), '(missing)'), x from base
    union all select 'Weekday',                day_name, x from base
),
grp as (select factor, grp, count(*) as n, avg(x) as m from long group by 1, 2)
select factor,
       count(*) as groups,
       round(100.0 * sum(n * (m - mu) * (m - mu)) / ss_total, 2) as pct_of_variation_associated
from grp cross join g cross join t
group by factor, mu, ss_total
order by pct_of_variation_associated desc;

-- Q11a Weather band effect on NON-grocery orders only (grocery orders are a separate, very fast service)
with b as (
    select weather_band,
           count(*)                           as n,
           avg(delivery_time_min)             as mean_min,
           var_samp(delivery_time_min)        as var_min,
           100.0 * sum(is_on_time) / count(*) as on_time_pct
    from marts.fact_deliveries
    where category <> 'Grocery'
    group by 1
),
c as (select mean_min as m0, var_min as v0, n as n0 from b where weather_band = 'clear')
select b.weather_band, b.n,
       round(b.mean_min, 1)    as avg_delivery_min,
       round(b.on_time_pct, 2) as on_time_pct,
       case when b.weather_band = 'clear' then null else round(b.mean_min - c.m0, 2) end as diff_vs_clear_min,
       case when b.weather_band = 'clear' then null
            else round(1.96 * sqrt(b.var_min / b.n + c.v0 / c.n0), 2) end                as ci95_halfwidth_min
from b cross join c
order by b.n desc;

-- Q11b Same comparison, non-grocery orders placed in the evening peak (hours 19 to 21), which holds order hour roughly constant
with b as (
    select weather_band,
           count(*)                           as n,
           avg(delivery_time_min)             as mean_min,
           var_samp(delivery_time_min)        as var_min,
           100.0 * sum(is_on_time) / count(*) as on_time_pct
    from marts.fact_deliveries
    where category <> 'Grocery' and order_hour between 19 and 21
    group by 1
),
c as (select mean_min as m0, var_min as v0, n as n0 from b where weather_band = 'clear')
select b.weather_band, b.n,
       round(b.mean_min, 1)    as avg_delivery_min,
       round(b.on_time_pct, 2) as on_time_pct,
       case when b.weather_band = 'clear' then null else round(b.mean_min - c.m0, 2) end as diff_vs_clear_min,
       case when b.weather_band = 'clear' then null
            else round(1.96 * sqrt(b.var_min / b.n + c.v0 / c.n0), 2) end                as ci95_halfwidth_min
from b cross join c
order by b.n desc;

-- Q12 Grocery versus other categories (delivery time and on-time rate)
select case when category = 'Grocery' then 'Grocery' else 'All other categories' end as category_group,
       count(*) as orders,
       round(avg(delivery_time_min), 1)             as avg_delivery_min,
       round(100.0 * sum(is_on_time) / count(*), 2) as on_time_pct
from marts.fact_deliveries
group by 1
order by 1;

-- Q10a Forecast outlook: next 7 days, latest snapshot
select count(*)                                        as cell_days,
       count(distinct weather_date)                    as days,
       min(load_date)                                  as snapshot_date,
       sum(risk_flag)                                  as flagged_cell_days,
       count(*) filter (where max_temp_c >= 38)        as cell_days_with_38c_or_more,
       count(*) filter (where max_precip_mm >= 0.1)    as cell_days_with_rain
from marts.fact_forecast_risk;

-- Q10b Hottest forecast cell-days
select l.cell_label, r.weather_date, round(r.max_temp_c, 1) as max_temp_c,
       round(r.max_precip_mm, 1) as max_precip_mm, r.risk_flag
from marts.fact_forecast_risk r
join marts.dim_location l on l.cell_id = r.cell_id
order by r.max_temp_c desc
limit 10;
