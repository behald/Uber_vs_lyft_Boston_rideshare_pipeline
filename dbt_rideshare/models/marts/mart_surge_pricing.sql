-- MART 4: Surge Pricing Analysis
-- When and where surge pricing hits hardest.

with rides as (
    select * from {{ ref('stg_rides') }}
)

select
    pickup_location,
    hour,
    time_of_day,
    cab_type,
    count(*)                                        as total_rides,
    count(case when is_surge then 1 end)            as surge_rides,
    round(avg(surge_multiplier), 3)                 as avg_surge_multiplier,
    round(max(surge_multiplier), 3)                 as max_surge_multiplier,
    round(avg(case when is_surge then price end), 2) as avg_surge_price,
    round(avg(case when not is_surge then price end), 2) as avg_normal_price,
    round(
        (avg(case when is_surge then price end) -
         avg(case when not is_surge then price end)), 2
    )                                               as surge_price_premium

from rides
group by pickup_location, hour, time_of_day, cab_type
order by avg_surge_multiplier desc
