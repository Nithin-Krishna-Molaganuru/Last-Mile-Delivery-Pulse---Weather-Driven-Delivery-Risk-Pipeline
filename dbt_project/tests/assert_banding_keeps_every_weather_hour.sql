-- Singular test: banding must neither drop nor duplicate weather hours.
-- Returns a row only when the banded row count differs from staging.
with banded as (select count(*) as n from {{ ref('int_weather_hourly_banded') }}),
     stg    as (select count(*) as n from {{ ref('stg_weather_hourly_historical') }})
select banded.n as banded_rows, stg.n as staging_rows
from banded cross join stg
where banded.n <> stg.n
