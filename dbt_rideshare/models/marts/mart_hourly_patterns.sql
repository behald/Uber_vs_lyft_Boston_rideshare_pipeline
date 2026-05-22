-- MART 7: Hourly Demand Patterns
-- Hour-by-hour demand, pricing, and surge patterns.

with rides as (
    select * from {{ ref('stg_rides') }}
)

select
    hour,
    time_of_day,
    cab_type,
    count(*)                                    as total_rides,
    round(avg(price), 2)                        as avg_price,
    round(avg(distance), 2)                     as avg_distance,
    round(avg(surge_multiplier), 3)             as avg_surge,
    count(case when is_surge then 1 end)        as surge_count,
    round(
        count(case when is_surge then 1 end) * 100.0 / count(*), 1
    )                                           as surge_pct,
    round(sum(price), 2)                        as total_revenue,
    count(distinct pickup_location)             as unique_pickup_areas,
    count(distinct dropoff_location)            as unique_dropoff_areas

from rides
group by hour, time_of_day, cab_type
order by hour
