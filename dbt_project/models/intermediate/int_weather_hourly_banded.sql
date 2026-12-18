-- One row per grid cell per hour of historical weather, plus its weather band.
-- Same grain as stg_weather_hourly_historical (weather_key). A test checks that no hour is
-- lost or duplicated by the banding, which is what keeps the later order join safe.

{{ assign_weather_band(ref('stg_weather_hourly_historical'), 'weather_key') }}
