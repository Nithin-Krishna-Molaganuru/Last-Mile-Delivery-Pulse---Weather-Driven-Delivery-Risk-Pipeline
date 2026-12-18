-- Staging: one row per delivery order (grain = order_id).
-- Renames and casts types, trims text, turns the 'NaN' placeholders into NULL, and adds
-- flags and location cells. No rows are dropped. Raw values stay available in the raw layer.
-- Only SQL that works on both DuckDB and BigQuery is used (see the dbt.* helper macros).

with source as (

    select * from {{ source('raw', 'delivery_orders') }}

),

typed as (

    select
        trim(order_id)                                                    as order_id,
        {{ dbt.safe_cast('trim(agent_age)', dbt.type_int()) }}            as agent_age,
        {{ dbt.safe_cast('trim(agent_rating)', dbt.type_float()) }}       as agent_rating,
        {{ dbt.safe_cast('trim(store_latitude)', dbt.type_float()) }}     as store_lat,
        {{ dbt.safe_cast('trim(store_longitude)', dbt.type_float()) }}    as store_lon,
        {{ dbt.safe_cast('trim(drop_latitude)', dbt.type_float()) }}      as drop_lat,
        {{ dbt.safe_cast('trim(drop_longitude)', dbt.type_float()) }}     as drop_lon,
        {{ dbt.safe_cast('trim(order_date)', 'date') }}                   as order_date,
        {{ clean_text('order_time') }}                                    as order_time_text,
        {{ clean_text('pickup_time') }}                                   as pickup_time_text,
        {{ clean_text('weather') }}                                       as weather_reported,
        {{ clean_text('traffic') }}                                       as traffic_reported,
        trim(vehicle)                                                     as vehicle,
        trim(area)                                                        as area,
        trim(category)                                                    as category,
        {{ dbt.safe_cast('trim(delivery_time)', dbt.type_int()) }}        as delivery_time_min
    from source

),

with_time as (

    select
        *,
        -- 'HH:MM:SS' text -> hour and minute-of-day (integer maths works on every warehouse)
        {{ dbt.safe_cast('substr(order_time_text, 1, 2)', dbt.type_int()) }} as order_hour,
        {{ dbt.safe_cast('substr(order_time_text, 1, 2)', dbt.type_int()) }} * 60
          + {{ dbt.safe_cast('substr(order_time_text, 4, 2)', dbt.type_int()) }} as order_minute_of_day,
        {{ dbt.safe_cast('substr(pickup_time_text, 1, 2)', dbt.type_int()) }} * 60
          + {{ dbt.safe_cast('substr(pickup_time_text, 4, 2)', dbt.type_int()) }} as pickup_minute_of_day
    from typed

),

flagged as (

    select
        *,
        -- Valid = store AND drop inside the India bounding box set in dbt_project.yml vars
        (    store_lat between {{ var('valid_lat_min') }} and {{ var('valid_lat_max') }}
         and store_lon between {{ var('valid_lon_min') }} and {{ var('valid_lon_max') }}
         and drop_lat  between {{ var('valid_lat_min') }} and {{ var('valid_lat_max') }}
         and drop_lon  between {{ var('valid_lon_min') }} and {{ var('valid_lon_max') }}
        )                                                                  as is_valid_location,
        pickup_minute_of_day < order_minute_of_day                         as pickup_crossed_midnight,
        agent_rating > 5                                                   as is_agent_rating_over_5,
        agent_age < 18                                                     as is_agent_under_18
    from with_time

)

select
    order_id,
    order_date,
    order_hour,
    order_time_text,
    pickup_time_text,
    -- minutes from order to pickup; add 24h when the pickup clock time is after midnight
    case
        when pickup_minute_of_day is null or order_minute_of_day is null then null
        when pickup_crossed_midnight then pickup_minute_of_day - order_minute_of_day + 1440
        else pickup_minute_of_day - order_minute_of_day
    end                                                                    as order_to_pickup_min,
    pickup_crossed_midnight,
    delivery_time_min,
    store_lat,
    store_lon,
    drop_lat,
    drop_lon,
    is_valid_location,
    -- weather grid cell of the STORE location (assumption A-10); NULL when coordinates are invalid
    case when is_valid_location
         then round(store_lat / {{ var('cell_size') }}) * {{ var('cell_size') }} end   as cell_lat,
    case when is_valid_location
         then round(store_lon / {{ var('cell_size') }}) * {{ var('cell_size') }} end   as cell_lon,
    case when is_valid_location
         then concat(
                cast(round(store_lat / {{ var('cell_size') }}) * {{ var('cell_size') }} as {{ dbt.type_string() }}),
                '|',
                cast(round(store_lon / {{ var('cell_size') }}) * {{ var('cell_size') }} as {{ dbt.type_string() }})
              ) end                                                        as cell_id,
    agent_age,
    agent_rating,
    is_agent_under_18,
    is_agent_rating_over_5,
    weather_reported,   -- in-file label, reference only (unreliable; see BRD A-05)
    traffic_reported,
    vehicle,
    area,
    category
from flagged
