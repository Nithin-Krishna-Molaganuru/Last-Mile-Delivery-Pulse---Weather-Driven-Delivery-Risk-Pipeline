-- Dimension: one row per calendar day from 2022 to 2027 (covers the order dates and the forecast dates).

with spine as (

    {{ dbt.date_spine(
        datepart="day",
        start_date="cast('2022-01-01' as date)",
        end_date="cast('2028-01-01' as date)"
    ) }}

)

select
    cast(date_day as date)                                   as date_day,
    extract(year from date_day)                              as year,
    extract(month from date_day)                             as month,
    {{ iso_dow('date_day') }}                                as iso_day_of_week,   -- 1 = Monday
    {{ day_name('date_day') }}                               as day_name,
    {{ iso_dow('date_day') }} in (6, 7)                      as is_weekend
from spine
