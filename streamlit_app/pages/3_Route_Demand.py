"""
Route Intelligence — Deep dive into route demand, distance analysis, and pricing efficiency.
"""

import streamlit as st
import plotly.express as px
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import query, table_exists

st.set_page_config(page_title="Route Intelligence", page_icon="🗺️", layout="wide")
st.title("🗺️ Route Intelligence")
st.caption("Route demand, distance analysis, and pricing efficiency")

if not table_exists("main", "mart_route_demand"):
    st.warning("dbt marts not yet built. Run the batch pipeline first.")
    st.stop()

# ------------------------------------------------------------------
# Top Routes
# ------------------------------------------------------------------
st.subheader("Top 20 Routes by Demand")
routes = query("""
    SELECT pickup_location, dropoff_location, total_rides,
           avg_price, avg_distance, avg_price_per_mile, avg_surge,
           peak_rides, offpeak_rides
    FROM mart_route_demand
    ORDER BY total_rides DESC
    LIMIT 20
""")
routes["route"] = routes["pickup_location"] + " → " + routes["dropoff_location"]
routes["peak_ratio"] = (routes["peak_rides"] / routes["total_rides"] * 100).round(1)

fig = px.bar(routes, x="route", y="total_rides", color="avg_surge",
             color_continuous_scale="RdYlGn_r",
             hover_data=["avg_price", "avg_distance", "peak_ratio"],
             title="Top Routes (colored by avg surge)")
fig.update_xaxes(tickangle=45)
st.plotly_chart(fig, use_container_width=True)

# ------------------------------------------------------------------
# Distance Bucket Analysis
# ------------------------------------------------------------------
st.subheader("Price Efficiency by Distance")
dist = query("SELECT * FROM mart_ride_distances ORDER BY distance_bucket, cab_type")

col1, col2 = st.columns(2)
with col1:
    fig = px.bar(dist, x="distance_bucket", y="avg_price_per_mile",
                 color="cab_type", barmode="group",
                 title="Avg Price per Mile by Distance Bucket")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    fig = px.bar(dist, x="distance_bucket", y="total_rides",
                 color="cab_type", barmode="group",
                 title="Ride Volume by Distance Bucket")
    st.plotly_chart(fig, use_container_width=True)

# ------------------------------------------------------------------
# Route pricing scatter
# ------------------------------------------------------------------
st.subheader("Route Pricing Landscape")
fig = px.scatter(routes, x="avg_distance", y="avg_price",
                 size="total_rides", color="avg_surge",
                 hover_name="route",
                 color_continuous_scale="YlOrRd",
                 title="Distance vs Price (bubble = demand, color = surge)")
st.plotly_chart(fig, use_container_width=True)

# ------------------------------------------------------------------
# Peak vs Off-Peak
# ------------------------------------------------------------------
st.subheader("Peak vs Off-Peak Demand")
fig = px.scatter(routes, x="peak_rides", y="offpeak_rides",
                 size="total_rides", hover_name="route",
                 color="avg_price",
                 title="Peak vs Off-Peak Rides per Route")
fig.add_shape(type="line", x0=0, y0=0, x1=routes["peak_rides"].max(),
              y1=routes["peak_rides"].max(), line=dict(dash="dash", color="gray"))
st.plotly_chart(fig, use_container_width=True)

# ------------------------------------------------------------------
# Raw data
# ------------------------------------------------------------------
with st.expander("View Raw Route Data"):
    st.dataframe(routes, use_container_width=True, hide_index=True)
