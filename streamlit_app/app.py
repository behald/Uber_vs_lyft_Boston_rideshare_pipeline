"""
Boston Rideshare Analytics Platform — Main Streamlit App.

Unified dashboard serving both batch analytics and real-time streaming views.
"""

import streamlit as st

st.set_page_config(
    page_title="Boston Rideshare Analytics",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🚗 Boston Rideshare Analytics Platform")
st.markdown("**Lambda Architecture** — Real-time + Batch Processing")

st.divider()

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("### 📊 Batch Analytics")
    st.markdown(
        "Historical analysis from **3.5M+ rides**. "
        "Revenue, routes, surge pricing, weather impact, and more."
    )
    st.page_link("pages/1_Batch_Analytics.py", label="Open Batch Dashboard →")

with col2:
    st.markdown("### ⚡ Streaming Dashboard")
    st.markdown(
        "Live metrics from Kafka stream. "
        "Auto-refreshes every 5-20 seconds with real-time KPIs."
    )
    st.page_link("pages/2_Streaming_Dashboard.py", label="Open Streaming Dashboard →")

with col3:
    st.markdown("### 🗺️ Route Intelligence")
    st.markdown(
        "Route demand heatmaps, pricing efficiency, "
        "and Uber vs Lyft head-to-head comparison."
    )
    st.page_link("pages/3_Route_Demand.py", label="Open Route Intelligence →")

st.divider()

st.markdown("""
### Architecture
```
Kaggle → Landing Parquet → Bronze Parquet → DuckDB Warehouse → dbt Marts → Streamlit
                                    ↓
               Kafka Producer → Kafka Broker → DuckDB Live Tables → Streamlit (auto-refresh)
```

### Tech Stack
`Python` · `DuckDB` · `Kafka` · `Airflow` · `dbt` · `Streamlit` · `Docker` · `Parquet`
""")
