-- MART 8: Uber vs Lyft Comparison
-- Head-to-head comparison across all dimensions.

with rides as (
    select * from {{ ref('stg_rides') }}
)

select
    cab_type,
    service_name,
    count(*)                                    as total_rides,
    round(avg(price), 2)                        as avg_price,
    round(median(price), 2)                     as median_price,
    round(avg(distance), 2)                     as avg_distance,
    round(avg(price_per_mile), 2)               as avg_price_per_mile,
    round(avg(surge_multiplier), 3)             as avg_surge,
    round(max(surge_multiplier), 3)             as max_surge,
    count(case when is_surge then 1 end)        as surge_rides,
    round(stddev(price), 2)                     as price_volatility,
    round(min(price), 2)                        as cheapest_ride,
    round(max(price), 2)                        as most_expensive_ride,
    -- Market share within this service tier
    round(
        count(*) * 100.0 / sum(count(*)) over (partition by service_name), 1
    )                                           as market_share_pct

from rides
group by cab_type, service_name
order by cab_type, total_rides desc
