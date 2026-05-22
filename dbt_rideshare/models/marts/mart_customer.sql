-- MART 2: Customer Analysis
-- Demand patterns by time of day and location.

with rides as (
    select * from {{ ref('stg_rides') }}
)

select
    pickup_location,
    dropoff_location,
    time_of_day,
    cab_type,
    count(*)                            as ride_count,
    round(avg(price), 2)                as avg_price,
    round(avg(distance), 2)             as avg_distance,
    round(avg(surge_multiplier), 2)     as avg_surge,
    round(min(price), 2)                as min_price,
    round(max(price), 2)                as max_price,
    count(distinct service_name)        as service_variety

from rides
group by pickup_location, dropoff_location, time_of_day, cab_type
order by ride_count desc
