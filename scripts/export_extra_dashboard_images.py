"""
Export additional visualizations from the old Boston Rideshare dashboard
that are NOT covered by the current pipeline dashboards.

Generates images for: surge analysis, day-of-week patterns, temperature impact,
distance analysis, correlation heatmap, and product performance.
"""

import os
import sys
import duckdb
import pandas as pd
import numpy as np
import plotly.express as px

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


# Load raw staging data for detailed analysis
print("Loading staging data from raw.rides...")
trips = query("""
    SELECT cab_type, source, destination, name,
           price, distance, surge_multiplier,
           hour, day, month, temperature, humidity
    FROM raw.rides
    WHERE price > 0 AND distance > 0
""")
trips["price_per_mile"] = trips["price"] / trips["distance"].replace(0, np.nan)

print(f"  Loaded {len(trips):,} rows\n")

# ==================================================================
# 1. Surge Analysis: Uber vs Lyft
# ==================================================================
print("[1] Surge Analysis")

trips["is_surge"] = trips["surge_multiplier"] > 1.0
surge_agg = trips.groupby("cab_type", as_index=False).agg(
    surge_rate=("is_surge", "mean"),
    avg_surge_multiplier=("surge_multiplier", "mean"),
    max_surge_multiplier=("surge_multiplier", "max"),
    rides=("price", "size")
)

fig = px.bar(surge_agg, x="cab_type", y="surge_rate",
             color="cab_type", text_auto=".2%",
             title="Surge Rate by Platform (Uber vs Lyft)")
save(fig, "18_surge_rate_by_platform")

fig = px.bar(surge_agg, x="cab_type", y="avg_surge_multiplier",
             color="cab_type", text_auto=".3f",
             title="Average Surge Multiplier by Platform")
save(fig, "19_avg_surge_multiplier_platform")

# ==================================================================
# 2. Day of Week Patterns
# ==================================================================
print("\n[2] Day of Week Patterns")

# Map day number to day name (1=Mon assumption based on dataset)
day_map = {1: "Monday", 2: "Tuesday", 3: "Wednesday", 4: "Thursday",
           5: "Friday", 6: "Saturday", 7: "Sunday"}
order_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

trips["day_name"] = trips["day"].map(day_map)

# Rides by day with surge buckets
bins = [-np.inf, 1.0, 1.25, 1.5, np.inf]
labels_bins = ["1.0 (no surge)", "1.01-1.25", "1.26-1.50", "1.51+"]
trips["surge_bucket"] = pd.cut(trips["surge_multiplier"], bins=bins, labels=labels_bins, include_lowest=True).astype(str)

rides_dow = trips.groupby(["day_name", "surge_bucket"], as_index=False).agg(
    total_rides=("price", "size")
)
rides_dow["day_name"] = pd.Categorical(rides_dow["day_name"], categories=order_days, ordered=True)
rides_dow = rides_dow.sort_values("day_name")

fig = px.bar(rides_dow, x="day_name", y="total_rides", color="surge_bucket",
             barmode="stack", title="Total Rides by Day of Week (Surge Bucket Breakdown)")
save(fig, "20_rides_by_day_of_week_surge")

# Revenue by day
rev_dow = trips.groupby("day_name", as_index=False).agg(
    total_revenue=("price", "sum"),
    total_rides=("price", "size")
)
rev_dow["day_name"] = pd.Categorical(rev_dow["day_name"], categories=order_days, ordered=True)
rev_dow = rev_dow.sort_values("day_name")

fig = px.bar(rev_dow, x="day_name", y="total_revenue", text_auto="$.2s",
             title="Total Revenue by Day of Week")
save(fig, "21_revenue_by_day_of_week")

# ==================================================================
# 3. Demand vs Temperature
# ==================================================================
print("\n[3] Temperature Impact")

temp_data = trips.dropna(subset=["temperature"]).copy()
temp_data["temp_bucket"] = pd.cut(temp_data["temperature"], bins=12).astype(str)

temp_rides = temp_data.groupby("temp_bucket", as_index=False).agg(
    total_rides=("price", "size"),
    total_revenue=("price", "sum"),
    avg_price=("price", "mean")
)

fig = px.bar(temp_rides, x="temp_bucket", y="total_rides",
             title="Ride Demand vs Temperature Bucket")
fig.update_xaxes(tickangle=45)
save(fig, "22_demand_vs_temperature")

# ==================================================================
# 4. Average Distance by Hour
# ==================================================================
print("\n[4] Distance by Hour")

avg_dist = trips.groupby(["hour", "cab_type"], as_index=False).agg(
    avg_distance=("distance", "mean")
)

fig = px.line(avg_dist, x="hour", y="avg_distance", color="cab_type",
              markers=True, title="Average Ride Distance by Hour (Uber vs Lyft)")
save(fig, "23_avg_distance_by_hour")

# ==================================================================
# 5. Price vs Distance Scatter
# ==================================================================
print("\n[5] Price vs Distance")

sample = trips.sample(n=min(50000, len(trips)), random_state=42)

fig = px.scatter(sample, x="distance", y="price", color="cab_type",
                 opacity=0.3, title="Distance vs Price (sampled)")
save(fig, "24_distance_vs_price_scatter")

fig = px.scatter(sample, x="distance", y="price_per_mile", color="cab_type",
                 opacity=0.3, title="Distance vs Price per Mile (sampled)")
fig.update_yaxes(range=[0, 30])
save(fig, "25_distance_vs_price_per_mile")

# ==================================================================
# 6. Correlation Heatmap
# ==================================================================
print("\n[6] Correlation Heatmap")

num_cols = trips.select_dtypes(include="number").columns.tolist()
corr = trips[num_cols].corr()

fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r",
                title="Price Correlation Heatmap (All Numeric Variables)")
fig.update_layout(width=900, height=700)
save(fig, "26_correlation_heatmap")

# ==================================================================
# 7. Product (Service) Performance
# ==================================================================
print("\n[7] Product Performance")

prod = trips.groupby(["name", "cab_type"], as_index=False).agg(
    rides=("price", "size"),
    revenue=("price", "sum"),
    avg_price=("price", "mean"),
    avg_price_per_mile=("price_per_mile", "mean")
).sort_values("revenue", ascending=False)

prod_top = prod.head(15)

fig = px.bar(prod_top.sort_values("revenue", ascending=True),
             x="revenue", y="name", color="cab_type",
             orientation="h", title="Top 15 Products by Revenue")
save(fig, "27_product_performance_revenue")

fig = px.bar(prod_top.sort_values("avg_price_per_mile", ascending=True),
             x="avg_price_per_mile", y="name", color="cab_type",
             orientation="h", title="Top 15 Products by Avg Price per Mile")
save(fig, "28_product_price_per_mile")

# ==================================================================
# 8. Surge by Temperature (Weather-Revenue Impact)
# ==================================================================
print("\n[8] Surge by Temperature")

temp_surge = temp_data.groupby(["temp_bucket", "cab_type"], as_index=False).agg(
    surge_rate=("is_surge", "mean"),
    avg_surge=("surge_multiplier", "mean")
)

fig = px.bar(temp_surge, x="temp_bucket", y="surge_rate", color="cab_type",
             barmode="group", title="Surge Rate by Temperature Bucket (Uber vs Lyft)")
fig.update_xaxes(tickangle=45)
save(fig, "29_surge_rate_by_temperature")

# ==================================================================
# 9. Price Distribution (Histogram)
# ==================================================================
print("\n[9] Price Distribution")

fig = px.histogram(trips, x="price", color="cab_type", nbins=50,
                   barmode="overlay", opacity=0.7,
                   title="Price Distribution: Uber vs Lyft")
fig.update_xaxes(range=[0, 60])
save(fig, "30_price_distribution_histogram")

# ==================================================================
# 10. Surge Multiplier Distribution (Box Plot)
# ==================================================================
print("\n[10] Surge Distribution")

fig = px.box(trips[trips["surge_multiplier"] > 1.0], x="cab_type", y="surge_multiplier",
             color="cab_type", title="Surge Multiplier Distribution (Surge Rides Only)")
save(fig, "31_surge_multiplier_boxplot")

print(f"\nDone! All additional images saved to: {OUTPUT_DIR}")
