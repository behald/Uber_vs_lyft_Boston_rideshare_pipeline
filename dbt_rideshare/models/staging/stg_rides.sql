-- Staging view over raw.rides with clean column names and type casts.

with source as (
    select * from raw.rides
)

select
    id                                  as ride_id,
    source                              as pickup_location,
    destination                         as dropoff_location,
    cab_type,
    name                                as service_name,
    price,
    distance,
    surge_multiplier,
    hour,
    day,
    month,
    latitude                            as pickup_lat,
    longitude                           as pickup_lon,
    temperature,
    apparenttemperature                 as feels_like_temp,
    humidity,
    windspeed                           as wind_speed,
    visibility,
    pressure,
    cloudcover                          as cloud_cover,
    precipintensity                     as precip_intensity,
    precipprobability                   as precip_probability,
    short_summary                       as weather_summary,
    long_summary                        as weather_detail,
    ozone,
    moonphase                           as moon_phase,
    uvindex                             as uv_index,
    event_datetime,
    -- Derived columns
    price / nullif(distance, 0)         as price_per_mile,
    case
        when surge_multiplier > 1.0 then true
        else false
    end                                 as is_surge,
    case
        when hour between 6 and 9 then 'morning_rush'
        when hour between 10 and 15 then 'midday'
        when hour between 16 and 19 then 'evening_rush'
        when hour between 20 and 23 then 'night'
        else 'late_night'
    end                                 as time_of_day

from source
where price is not null
  and distance > 0
