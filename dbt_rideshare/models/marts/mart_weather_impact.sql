-- MART 5: Weather Impact on Rides
-- How weather conditions affect pricing and demand.

with rides as (
    select * from {{ ref('stg_rides') }}
)

select
    weather_summary,
    cab_type,
    count(*)                                    as total_rides,
    round(avg(price), 2)                        as avg_price,
    round(avg(surge_multiplier), 3)             as avg_surge,
    round(avg(temperature), 1)                  as avg_temp,
    round(avg(humidity), 3)                     as avg_humidity,
    round(avg(wind_speed), 1)                   as avg_wind_speed,
    round(avg(precip_probability), 3)           as avg_precip_prob,
    round(avg(visibility), 1)                   as avg_visibility,
    -- Weather severity buckets
    round(avg(case when precip_probability > 0.5 then price end), 2) as avg_price_rainy,
    round(avg(case when precip_probability <= 0.1 then price end), 2) as avg_price_clear,
    round(avg(case when temperature < 32 then price end), 2)          as avg_price_freezing,
    round(avg(case when temperature > 70 then price end), 2)          as avg_price_warm

from rides
group by weather_summary, cab_type
having count(*) >= 50
order by total_rides desc
