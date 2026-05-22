-- MART 6: Ride Distance Analysis
-- Distance distribution and pricing efficiency by distance bucket.

with rides as (
    select * from {{ ref('stg_rides') }}
),

bucketed as (
    select
        *,
        case
            when distance < 1   then '0-1 mi'
            when distance < 3   then '1-3 mi'
            when distance < 5   then '3-5 mi'
            when distance < 10  then '5-10 mi'
            else '10+ mi'
        end as distance_bucket
    from rides
)

select
    distance_bucket,
    cab_type,
    service_name,
    count(*)                            as total_rides,
    round(avg(distance), 2)             as avg_distance,
    round(avg(price), 2)                as avg_price,
    round(avg(price_per_mile), 2)       as avg_price_per_mile,
    round(min(price), 2)                as min_price,
    round(max(price), 2)                as max_price,
    round(avg(surge_multiplier), 3)     as avg_surge,
    round(stddev(price), 2)             as price_stddev

from bucketed
group by distance_bucket, cab_type, service_name
order by distance_bucket, cab_type
