{#
  Give every weather hour exactly one band from the weather_band_rules seed.
  Rules are tried in priority order and the first match wins, so an hour can never be
  duplicated (no fan-out). The last rule ('clear') matches everything, so no hour is left without a band.

  relation   : a table, view or CTE name with the hourly weather columns
  key_column : the unique key of that relation (weather_key or forecast_key)
#}
{% macro assign_weather_band(relation, key_column) -%}
select h.*, m.band_name as weather_band
from {{ relation }} as h
join (
    select
        h2.{{ key_column }} as band_key,
        r.band_name,
        row_number() over (partition by h2.{{ key_column }} order by r.priority) as rn
    from {{ relation }} as h2
    join {{ ref('weather_band_rules') }} as r
      on (r.precip_min_mm    is null or h2.precipitation_mm >= r.precip_min_mm)
     and (r.temp_min_c       is null or h2.temperature_c    >= r.temp_min_c)
     and (r.visibility_max_m is null or h2.visibility_m     <  r.visibility_max_m)
) as m
  on m.band_key = h.{{ key_column }}
 and m.rn = 1
{%- endmacro %}
