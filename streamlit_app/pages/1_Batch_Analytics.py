"""
Batch Analytics Dashboard — powered by dbt marts in DuckDB.
"""

import streamlit as st
import plotly.express as px
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import query, table_exists

st.set_page_config(page_title="Batch Analytics", page_icon="📊", layout="wide")
st.title("📊 Batch Analytics Dashboard")
st.caption("Historical analysis from dbt business marts")

# ------------------------------------------------------------------
# Sidebar filters
# ------------------------------------------------------------------
st.sidebar.header("Filters")
cab_filter = st.sidebar.multiselect("Cab Type", ["Uber", "Lyft"], default=["Uber", "Lyft"])
cab_clause = ", ".join(f"'{c}'" for c in cab_filter)

# ------------------------------------------------------------------
# KPI Cards
# ------------------------------------------------------------------
st.subheader("Key Metrics")

if not table_exists("main", "mart_revenue"):
    st.warning("dbt marts not yet built. Run the batch pipeline first.")
    st.stop()

kpi = query(f"""
    SELECT
        sum(total_rides)    as rides,
        sum(total_revenue)  as revenue,
        avg(avg_price)      as avg_price,
        avg(surge_pct)      as surge_pct
    FROM mart_revenue
    WHERE cab_type IN ({cab_clause})
""")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Rides", f"{kpi['rides'].iloc[0]:,.0f}")
c2.metric("Total Revenue", f"${kpi['revenue'].iloc[0]:,.0f}")
c3.metric("Avg Price", f"${kpi['avg_price'].iloc[0]:.2f}")
c4.metric("Surge %", f"{kpi['surge_pct'].iloc[0]:.1f}%")

st.divider()

# ------------------------------------------------------------------
# Revenue by Service
# ------------------------------------------------------------------
col1, col2 = st.columns(2)

with col1:
    st.subheader("Revenue by Service")
    rev = query(f"""
        SELECT service_name, sum(total_revenue) as revenue, sum(total_rides) as rides
        FROM mart_revenue
        WHERE cab_type IN ({cab_clause})
        GROUP BY service_name
        ORDER BY revenue DESC
    """)
    fig = px.bar(rev, x="service_name", y="revenue", color="service_name",
                 text_auto="$.2s", title="Revenue by Service Tier")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("Hourly Demand Patterns")
    hourly = query(f"""
        SELECT hour, cab_type, sum(total_rides) as rides, avg(avg_surge) as avg_surge
        FROM mart_hourly_patterns
        WHERE cab_type IN ({cab_clause})
        GROUP BY hour, cab_type
        ORDER BY hour
    """)
    fig = px.line(hourly, x="hour", y="rides", color="cab_type",
                  title="Rides by Hour of Day")
    st.plotly_chart(fig, use_container_width=True)

# ------------------------------------------------------------------
# Weather Impact
# ------------------------------------------------------------------
st.subheader("Weather Impact on Pricing")
weather = query(f"""
    SELECT weather_summary, cab_type, total_rides, avg_price, avg_surge
    FROM mart_weather_impact
    WHERE cab_type IN ({cab_clause})
    ORDER BY total_rides DESC
    LIMIT 20
""")
fig = px.scatter(weather, x="avg_price", y="avg_surge", size="total_rides",
                 color="weather_summary", hover_name="weather_summary",
                 title="Price vs Surge by Weather Condition")
st.plotly_chart(fig, use_container_width=True)

# ------------------------------------------------------------------
# Uber vs Lyft Comparison
# ------------------------------------------------------------------
st.subheader("Uber vs Lyft Head-to-Head")
comp = query("SELECT * FROM mart_cab_comparison ORDER BY total_rides DESC")
st.dataframe(comp, use_container_width=True, hide_index=True)

# ------------------------------------------------------------------
# Surge Pricing Heatmap
# ------------------------------------------------------------------
st.subheader("Surge Pricing Heatmap")
surge = query(f"""
    SELECT pickup_location, hour,
           avg(avg_surge_multiplier) as surge
    FROM mart_surge_pricing
    WHERE cab_type IN ({cab_clause})
    GROUP BY pickup_location, hour
""")
pivot = surge.pivot_table(index="pickup_location", columns="hour", values="surge", fill_value=1.0)
fig = px.imshow(pivot, aspect="auto", color_continuous_scale="YlOrRd",
                title="Surge Multiplier: Location x Hour")
st.plotly_chart(fig, use_container_width=True)
