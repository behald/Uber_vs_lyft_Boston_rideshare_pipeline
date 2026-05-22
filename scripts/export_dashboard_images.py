"""
Export all Streamlit dashboard visualizations as static PNG images.
Runs inside the Airflow container with access to DuckDB.
Saves images to /opt/airflow/data/dashboard_screenshots/
"""

import os
import sys
import duckdb
import pandas as pd
import plotly.express as px
import plotly.io as pio

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import DUCKDB_PATH

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dashboard_screenshots")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def query(sql):
    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    try:
        return con.execute(sql).fetchdf()
    finally:
        con.close()


def save(fig, name):
    path = os.path.join(OUTPUT_DIR, f"{name}.png")
    fig.write_image(path, width=1200, height=600, scale=2)
    print(f"  Saved: {path}")


# ==================================================================
# PAGE 1: Batch Analytics
# ==================================================================
print("\n[1/4] Batch Analytics")

# Revenue by Service
rev = query("""
    SELECT service_name, sum(total_revenue) as revenue, sum(total_rides) as rides
    FROM mart_revenue
    GROUP BY service_name
    ORDER BY revenue DESC
""")
fig = px.bar(rev, x="service_name", y="revenue", color="service_name",
             text_auto="$.2s", title="Revenue by Service Tier")
save(fig, "01_batch_revenue_by_service")

# Hourly Demand
hourly = query("""
    SELECT hour, cab_type, sum(total_rides) as rides
    FROM mart_hourly_patterns
    GROUP BY hour, cab_type
    ORDER BY hour
""")
fig = px.line(hourly, x="hour", y="rides", color="cab_type",
              title="Rides by Hour of Day")
save(fig, "02_batch_hourly_demand")

# Weather Impact
weather = query("""
    SELECT weather_summary, cab_type, total_rides, avg_price, avg_surge
    FROM mart_weather_impact
    ORDER BY total_rides DESC
    LIMIT 20
""")
fig = px.scatter(weather, x="avg_price", y="avg_surge", size="total_rides",
                 color="weather_summary", hover_name="weather_summary",
                 title="Price vs Surge by Weather Condition")
save(fig, "03_batch_weather_impact")

# Surge Heatmap
surge = query("""
    SELECT pickup_location, hour,
           avg(avg_surge_multiplier) as surge
    FROM mart_surge_pricing
    GROUP BY pickup_location, hour
""")
pivot = surge.pivot_table(index="pickup_location", columns="hour", values="surge", fill_value=1.0)
fig = px.imshow(pivot, aspect="auto", color_continuous_scale="YlOrRd",
                title="Surge Multiplier: Location x Hour")
save(fig, "04_batch_surge_heatmap")

# ==================================================================
# PAGE 2: Streaming Dashboard
# ==================================================================
print("\n[2/4] Streaming Dashboard")

# Route demand (all time since real-time window may be empty)
routes = query("""
    SELECT source as pickup, destination as dropoff, count(*) as rides,
           round(avg(price), 2) as avg_price
    FROM realtime.rides_rt_clean
    GROUP BY source, destination
    ORDER BY rides DESC
    LIMIT 15
""")
if not routes.empty:
    routes["route"] = routes["pickup"] + " -> " + routes["dropoff"]
    fig = px.bar(routes, x="route", y="rides", color="avg_price",
                 color_continuous_scale="Viridis",
                 title="Real-Time Top Routes by Demand")
    fig.update_xaxes(tickangle=45)
    save(fig, "05_stream_route_demand")

# Revenue by cab type (all time)
cab_rev = query("""
    SELECT cab_type, count(*) as rides,
           round(sum(price), 2) as revenue,
           round(avg(surge_multiplier), 3) as avg_surge
    FROM realtime.rides_rt_clean
    GROUP BY cab_type
""")
if not cab_rev.empty:
    fig = px.pie(cab_rev, values="revenue", names="cab_type",
                 title="Real-Time Revenue Split: Uber vs Lyft", hole=0.4)
    save(fig, "06_stream_revenue_pie")

# Surge distribution
surge_dist = query("""
    SELECT source as location,
           round(avg(surge_multiplier), 3) as avg_surge,
           count(*) as rides
    FROM realtime.rides_rt_clean
    WHERE surge_multiplier > 1.0
    GROUP BY source
    ORDER BY avg_surge DESC
    LIMIT 15
""")
if not surge_dist.empty:
    fig = px.bar(surge_dist, x="location", y="avg_surge", color="rides",
                 title="Real-Time Surge Zones")
    fig.update_xaxes(tickangle=45)
    save(fig, "07_stream_surge_zones")

# ==================================================================
# PAGE 3: Route Intelligence
# ==================================================================
print("\n[3/4] Route Intelligence")

routes_full = query("""
    SELECT pickup_location, dropoff_location, total_rides,
           avg_price, avg_distance, avg_price_per_mile, avg_surge,
           peak_rides, offpeak_rides
    FROM mart_route_demand
    ORDER BY total_rides DESC
    LIMIT 20
""")
routes_full["route"] = routes_full["pickup_location"] + " -> " + routes_full["dropoff_location"]
routes_full["peak_ratio"] = (routes_full["peak_rides"] / routes_full["total_rides"] * 100).round(1)

fig = px.bar(routes_full, x="route", y="total_rides", color="avg_surge",
             color_continuous_scale="RdYlGn_r",
             title="Top Routes (colored by avg surge)")
fig.update_xaxes(tickangle=45)
save(fig, "08_route_top_demand")

# Distance bucket analysis
dist = query("SELECT * FROM mart_ride_distances ORDER BY distance_bucket, cab_type")
fig = px.bar(dist, x="distance_bucket", y="avg_price_per_mile",
             color="cab_type", barmode="group",
             title="Avg Price per Mile by Distance Bucket")
save(fig, "09_route_price_per_mile")

fig = px.bar(dist, x="distance_bucket", y="total_rides",
             color="cab_type", barmode="group",
             title="Ride Volume by Distance Bucket")
save(fig, "10_route_volume_by_distance")

# Route pricing scatter
fig = px.scatter(routes_full, x="avg_distance", y="avg_price",
                 size="total_rides", color="avg_surge",
                 hover_name="route",
                 color_continuous_scale="YlOrRd",
                 title="Distance vs Price (bubble = demand, color = surge)")
save(fig, "11_route_pricing_landscape")

# Peak vs Off-Peak
fig = px.scatter(routes_full, x="peak_rides", y="offpeak_rides",
                 size="total_rides", hover_name="route",
                 color="avg_price",
                 title="Peak vs Off-Peak Rides per Route")
fig.add_shape(type="line", x0=0, y0=0, x1=routes_full["peak_rides"].max(),
              y1=routes_full["peak_rides"].max(), line=dict(dash="dash", color="gray"))
save(fig, "12_route_peak_vs_offpeak")

# ==================================================================
# PAGE 4: Revenue Metrics
# ==================================================================
print("\n[4/4] Revenue Metrics")

overview = query("""
    SELECT cab_type,
           sum(total_rides) as rides,
           sum(total_revenue) as revenue,
           avg(avg_price) as avg_price,
           sum(surge_rides) as surge_rides,
           avg(surge_pct) as avg_surge_pct
    FROM mart_revenue
    GROUP BY cab_type
""")

fig = px.pie(overview, values="revenue", names="cab_type",
             title="Revenue Share: Uber vs Lyft", hole=0.4)
save(fig, "13_revenue_share_pie")

fig = px.bar(overview, x="cab_type", y=["revenue", "surge_rides"],
             barmode="group", title="Revenue & Surge Rides by Cab Type")
save(fig, "14_revenue_and_surge_bar")

# Monthly trend
monthly = query("""
    SELECT month, cab_type,
           sum(total_revenue) as revenue,
           sum(total_rides) as rides
    FROM mart_revenue
    GROUP BY month, cab_type
    ORDER BY month
""")
fig = px.line(monthly, x="month", y="revenue", color="cab_type",
              markers=True, title="Revenue by Month")
save(fig, "15_revenue_monthly_trend")

# Service tier treemap
services = query("""
    SELECT service_name, cab_type,
           sum(total_revenue) as revenue,
           sum(total_rides) as rides,
           avg(avg_price) as avg_price
    FROM mart_revenue
    GROUP BY service_name, cab_type
    ORDER BY revenue DESC
""")
fig = px.treemap(services, path=["cab_type", "service_name"], values="revenue",
                 color="avg_price", color_continuous_scale="Blues",
                 title="Revenue Treemap: Cab Type -> Service Tier")
save(fig, "16_revenue_treemap")

# Surge revenue premium
surge_rev = query("""
    SELECT service_name, cab_type,
           sum(total_revenue) as base_revenue,
           sum(surge_adjusted_revenue) as surge_revenue,
           avg(surge_pct) as avg_surge_pct
    FROM mart_revenue
    GROUP BY service_name, cab_type
    ORDER BY surge_revenue DESC
""")
surge_rev["surge_premium"] = surge_rev["surge_revenue"] - surge_rev["base_revenue"]
fig = px.bar(surge_rev, x="service_name", y="surge_premium", color="cab_type",
             barmode="group", title="Surge Revenue Premium by Service")
save(fig, "17_revenue_surge_premium")

print(f"\nDone! All images saved to: {OUTPUT_DIR}")
