"""
Streaming Dashboard — Real-time metrics from Kafka -> DuckDB live tables.
Auto-refreshes every 5-20 seconds.
"""

import time
import streamlit as st
import plotly.express as px
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import query, table_exists

st.set_page_config(page_title="Streaming Dashboard", page_icon="⚡", layout="wide")
st.title("⚡ Real-Time Streaming Dashboard")
st.caption("Live data from Kafka → DuckDB | Auto-refresh enabled")

# ------------------------------------------------------------------
# Auto-refresh control
# ------------------------------------------------------------------
refresh_rate = st.sidebar.slider("Refresh interval (seconds)", 5, 20, 10)
auto_refresh = st.sidebar.toggle("Auto-refresh", value=True)

if not table_exists("realtime", "rides_rt_clean"):
    st.warning("No streaming data yet. Start the speed layer pipeline first.")
    st.info("Run: `make stream-start` or trigger the `stream_pipeline` DAG in Airflow")
    st.stop()

# ------------------------------------------------------------------
# Live KPIs
# ------------------------------------------------------------------
placeholder = st.empty()

while True:
    with placeholder.container():
        st.subheader("Live Metrics")

        kpi = query("""
            SELECT
                count(*)                        as events_total,
                count(*) FILTER (WHERE ingested_at >= now() - INTERVAL '5 minutes') as events_5min,
                round(avg(price), 2)            as avg_price,
                round(avg(surge_multiplier), 3) as avg_surge,
                round(sum(price), 2)            as total_revenue
            FROM realtime.rides_rt_clean
        """)

        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Total Events", f"{kpi['events_total'].iloc[0]:,}")
        c2.metric("Events (5min)", f"{kpi['events_5min'].iloc[0]:,}")
        c3.metric("Avg Price", f"${kpi['avg_price'].iloc[0]:.2f}")
        c4.metric("Avg Surge", f"{kpi['avg_surge'].iloc[0]:.3f}x")
        c5.metric("Live Revenue", f"${kpi['total_revenue'].iloc[0]:,.0f}")

        st.divider()

        # ----------------------------------------------------------
        # Real-time route demand
        # ----------------------------------------------------------
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Real-Time Route Demand")
            routes = query("""
                SELECT source as pickup, destination as dropoff, count(*) as rides,
                       round(avg(price), 2) as avg_price
                FROM realtime.rides_rt_clean
                WHERE ingested_at >= now() - INTERVAL '10 minutes'
                GROUP BY source, destination
                ORDER BY rides DESC
                LIMIT 15
            """)
            if not routes.empty:
                routes["route"] = routes["pickup"] + " → " + routes["dropoff"]
                fig = px.bar(routes, x="route", y="rides", color="avg_price",
                             color_continuous_scale="Viridis",
                             title="Top Routes (Last 10 min)")
                fig.update_xaxes(tickangle=45)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Waiting for streaming data...")

        with col2:
            st.subheader("Live Revenue by Cab Type")
            cab_rev = query("""
                SELECT cab_type, count(*) as rides,
                       round(sum(price), 2) as revenue,
                       round(avg(surge_multiplier), 3) as avg_surge
                FROM realtime.rides_rt_clean
                WHERE ingested_at >= now() - INTERVAL '10 minutes'
                GROUP BY cab_type
            """)
            if not cab_rev.empty:
                fig = px.pie(cab_rev, values="revenue", names="cab_type",
                             title="Revenue Split (Last 10 min)",
                             hole=0.4)
                st.plotly_chart(fig, use_container_width=True)

        # ----------------------------------------------------------
        # Events per second timeline
        # ----------------------------------------------------------
        st.subheader("Events Per Second")
        eps = query("""
            SELECT
                date_trunc('second', ingested_at) as ts,
                count(*) as events
            FROM realtime.rides_rt_clean
            WHERE ingested_at >= now() - INTERVAL '5 minutes'
            GROUP BY ts
            ORDER BY ts
        """)
        if not eps.empty:
            fig = px.area(eps, x="ts", y="events", title="Throughput (events/sec)")
            st.plotly_chart(fig, use_container_width=True)

        # ----------------------------------------------------------
        # Surge zones (live)
        # ----------------------------------------------------------
        st.subheader("Active Surge Zones")
        surge = query("""
            SELECT source as location,
                   round(avg(surge_multiplier), 3) as avg_surge,
                   count(*) as rides
            FROM realtime.rides_rt_clean
            WHERE ingested_at >= now() - INTERVAL '5 minutes'
              AND surge_multiplier > 1.0
            GROUP BY source
            HAVING avg(surge_multiplier) >= 1.5
            ORDER BY avg_surge DESC
        """)
        if not surge.empty:
            st.dataframe(surge, use_container_width=True, hide_index=True)
        else:
            st.success("No active surge zones")

        st.caption(f"Last refreshed at {time.strftime('%H:%M:%S')} | "
                   f"Refreshing every {refresh_rate}s")

    if not auto_refresh:
        break

    time.sleep(refresh_rate)
    st.rerun()
