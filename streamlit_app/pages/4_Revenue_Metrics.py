"""
Revenue Metrics — Deep financial analysis across all dimensions.
"""

import streamlit as st
import plotly.express as px
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import query, table_exists

st.set_page_config(page_title="Revenue Metrics", page_icon="💰", layout="wide")
st.title("💰 Revenue Metrics")
st.caption("Financial analysis powered by dbt marts")

if not table_exists("main", "mart_revenue"):
    st.warning("dbt marts not yet built. Run the batch pipeline first.")
    st.stop()

# ------------------------------------------------------------------
# Revenue overview
# ------------------------------------------------------------------
st.subheader("Revenue Overview")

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

col1, col2 = st.columns(2)
with col1:
    fig = px.pie(overview, values="revenue", names="cab_type",
                 title="Revenue Share: Uber vs Lyft", hole=0.4)
    st.plotly_chart(fig, use_container_width=True)

with col2:
    fig = px.bar(overview, x="cab_type", y=["revenue", "surge_rides"],
                 barmode="group", title="Revenue & Surge Rides by Cab Type")
    st.plotly_chart(fig, use_container_width=True)

# ------------------------------------------------------------------
# Monthly revenue trend
# ------------------------------------------------------------------
st.subheader("Monthly Revenue Trend")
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
st.plotly_chart(fig, use_container_width=True)

# ------------------------------------------------------------------
# Service tier breakdown
# ------------------------------------------------------------------
st.subheader("Revenue by Service Tier")
services = query("""
    SELECT service_name, cab_type,
           sum(total_revenue) as revenue,
           sum(total_rides) as rides,
           avg(avg_price) as avg_price,
           avg(avg_price_per_mile) as avg_ppm
    FROM mart_revenue
    GROUP BY service_name, cab_type
    ORDER BY revenue DESC
""")
fig = px.treemap(services, path=["cab_type", "service_name"], values="revenue",
                 color="avg_price", color_continuous_scale="Blues",
                 title="Revenue Treemap: Cab Type → Service Tier")
st.plotly_chart(fig, use_container_width=True)

# ------------------------------------------------------------------
# Surge revenue impact
# ------------------------------------------------------------------
st.subheader("Surge Revenue Impact")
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
st.plotly_chart(fig, use_container_width=True)
