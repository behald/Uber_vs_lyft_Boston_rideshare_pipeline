-- MART 1: Revenue Analysis
-- Daily/monthly revenue by cab type and service tier.

with rides as (
    select * from {{ ref('stg_rides') }}
)

select
    cab_type,
    service_name,
    month,
    day,
    count(*)                                    as total_rides,
    round(sum(price), 2)                        as total_revenue,
    round(avg(price), 2)                        as avg_price,
    round(avg(price_per_mile), 2)               as avg_price_per_mile,
    round(sum(price * surge_multiplier), 2)     as surge_adjusted_revenue,
    count(case when is_surge then 1 end)        as surge_rides,
    round(
        count(case when is_surge then 1 end) * 100.0 / count(*), 1
    )                                           as surge_pct

from rides
group by cab_type, service_name, month, day
order by total_revenue desc
