-- MART 3: Route Demand
-- Most popular routes and their pricing dynamics.

with rides as (
    select * from {{ ref('stg_rides') }}
)

select
    pickup_location,
    dropoff_location,
    count(*)                                as total_rides,
    round(avg(price), 2)                    as avg_price,
    round(avg(distance), 2)                 as avg_distance,
    round(avg(price_per_mile), 2)           as avg_price_per_mile,
    round(avg(surge_multiplier), 2)         as avg_surge,
    round(stddev(price), 2)                 as price_stddev,
    count(distinct cab_type)                as cab_types_available,
    count(distinct service_name)            as services_available,
    -- Peak vs off-peak split
    count(case when time_of_day in ('morning_rush', 'evening_rush') then 1 end) as peak_rides,
    count(case when time_of_day not in ('morning_rush', 'evening_rush') then 1 end) as offpeak_rides

from rides
group by pickup_location, dropoff_location
having count(*) >= 10
order by total_rides desc
