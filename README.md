# Boston Rideshare Analytics Platform

**Lambda Architecture | Real-time + Batch Processing | Uber vs Lyft**

An end-to-end data engineering platform that processes 693K+ rideshare records through batch and real-time pipelines, producing 9 dbt business marts and live streaming dashboards — fully orchestrated with Airflow and containerized in Docker.

![Architecture](dashboard_screenshots/infrastructure.png)

---

## Tech Stack

| Layer | Tools |
|-------|-------|
| Orchestration | Apache Airflow 2.8, Docker Compose (7 containers) |
| Batch Processing | Python, Pandas, PyArrow, Parquet (Snappy) |
| Stream Processing | Apache Kafka (KRaft mode), DuckDB real-time tables |
| Warehouse | DuckDB (embedded OLAP) |
| Transformations | dbt-duckdb (9 models, 4 schema tests) |
| Dashboards | Streamlit (4 pages, auto-refresh streaming) |
| Infrastructure | Docker, PostgreSQL (Airflow metadata), Kafka UI |
| CI/CD | GitHub Actions (lint, test, Docker build) |

---

## Data Pipeline

### Batch Layer — Daily at 6 AM

5-step sequential pipeline: **Kaggle API** &rarr; **Landing Parquet** &rarr; **Bronze Parquet** &rarr; **DuckDB Warehouse** &rarr; **dbt Marts**

| Step | Task | Output | Impact |
|------|------|--------|--------|
| 1 | `fetch_kaggle_data` | 693,071 raw CSV rows | Automated credential injection from env vars |
| 2 | `csv_to_landing_parquet` | `rides.parquet` (Snappy) | Schema-on-read, explicit dtype mapping |
| 3 | `landing_to_bronze` | 632,387 clean rows | **8.8% data filtered** — nulls, duplicates, IQR outliers |
| 4 | `bronze_to_duckdb` | `raw.rides` table | Loaded into DuckDB OLAP warehouse |
| 5 | `run_dbt_models` | 1 view + 8 tables | **9/9 models OK, 4/4 tests PASS** in 1.39s |

**Total batch runtime: 54 seconds end-to-end.**

![Batch DAG — all 5 tasks green](dashboard_screenshots/Screenshot%202026-05-21%20181509.png)

![Batch Gantt — total runtime 54s](dashboard_screenshots/Screenshot%202026-05-21%20181402.png)

![dbt — 9 models, 4 data tests, 0 errors](dashboard_screenshots/Screenshot%202026-05-21%20185039.png)

![dbt complete — PASS=9 WARN=0 ERROR=0](dashboard_screenshots/Screenshot%202026-05-21%20185143.png)

### Speed Layer — Every 5 Minutes

2-step streaming pipeline: **Kafka Producer** &rarr; **Kafka Consumer** &rarr; **DuckDB Live Tables**

| Metric | Value |
|--------|-------|
| Events per DAG run | 2,000 produced, up to 5,000 consumed |
| Producer runtime | ~3 seconds |
| Consumer runtime | ~6 seconds |
| Total events ingested | **589,142+** into `realtime.rides_rt_clean` |
| Kafka topic size | **930,780 messages (720 MB)** |
| Consumer group | `duckdb-rt-consumer` with offset tracking |

![Stream DAG — producer + consumer both green](dashboard_screenshots/Screenshot%202026-05-21%20180232.png)

![Stream pipeline runs — all success, 8-13s each](dashboard_screenshots/Screenshot%202026-05-21%20183934.png)

### Infrastructure — 7 Docker Containers

![docker ps — all containers healthy](dashboard_screenshots/Screenshot%202026-05-21%20184542.png)

![Kafka UI — 930K messages on rideshare_topic](dashboard_screenshots/Screenshot%202026-05-21%20184624.png)

![Airflow — MetaDatabase HEALTHY, Scheduler HEALTHY](dashboard_screenshots/Screenshot%202026-05-21%20161444.png)

---

## dbt Business Marts

| Mart | Description | Type |
|------|-------------|------|
| `stg_rides` | Staging view — price_per_mile, is_surge, time_of_day | View |
| `mart_revenue` | Revenue by service tier, cab type, month | Table |
| `mart_customer` | Customer behavior patterns | Table |
| `mart_route_demand` | Route demand with peak/offpeak split | Table |
| `mart_surge_pricing` | Surge heatmap by location and hour | Table |
| `mart_weather_impact` | Weather effect on pricing | Table |
| `mart_ride_distances` | Distance bucket analysis | Table |
| `mart_hourly_patterns` | 24-hour demand curves | Table |
| `mart_cab_comparison` | Uber vs Lyft head-to-head | Table |

---

## Dashboard Visualizations

### Batch Analytics

| | |
|---|---|
| ![Revenue by Service](dashboard_screenshots/01_batch_revenue_by_service.png) | ![Hourly Demand](dashboard_screenshots/02_batch_hourly_demand.png) |
| Revenue by Service Tier | Rides by Hour (Uber vs Lyft) |
| ![Weather Impact](dashboard_screenshots/03_batch_weather_impact.png) | ![Surge Heatmap](dashboard_screenshots/04_batch_surge_heatmap.png) |
| Price vs Surge by Weather | Surge Heatmap (Location x Hour) |

### Real-Time Streaming

| | |
|---|---|
| ![Stream Routes](dashboard_screenshots/05_stream_route_demand.png) | ![Stream Revenue](dashboard_screenshots/06_stream_revenue_pie.png) |
| Live Top Routes by Demand | Real-Time Revenue Split |

### Route Intelligence

| | |
|---|---|
| ![Top Routes](dashboard_screenshots/08_route_top_demand.png) | ![Price per Mile](dashboard_screenshots/09_route_price_per_mile.png) |
| Top 20 Routes by Demand | Price per Mile by Distance |
| ![Pricing Landscape](dashboard_screenshots/11_route_pricing_landscape.png) | ![Peak vs Offpeak](dashboard_screenshots/12_route_peak_vs_offpeak.png) |
| Distance vs Price Bubble Chart | Peak vs Off-Peak Scatter |

### Revenue Metrics

| | |
|---|---|
| ![Revenue Share](dashboard_screenshots/13_revenue_share_pie.png) | ![Monthly Trend](dashboard_screenshots/15_revenue_monthly_trend.png) |
| Uber vs Lyft Revenue Share | Monthly Revenue Trend |
| ![Treemap](dashboard_screenshots/16_revenue_treemap.png) | ![Surge Premium](dashboard_screenshots/17_revenue_surge_premium.png) |
| Revenue Treemap | Surge Revenue Premium |

### Surge & Platform Analysis

| | |
|---|---|
| ![Surge Rate](dashboard_screenshots/18_surge_rate_by_platform.png) | ![Avg Surge](dashboard_screenshots/19_avg_surge_multiplier_platform.png) |
| Surge Rate: Uber vs Lyft | Avg Surge Multiplier |
| ![Surge by Temp](dashboard_screenshots/29_surge_rate_by_temperature.png) | ![Surge Box](dashboard_screenshots/31_surge_multiplier_boxplot.png) |
| Surge Rate by Temperature | Surge Multiplier Distribution |

### Temporal Patterns

| | |
|---|---|
| ![Day of Week](dashboard_screenshots/20_rides_by_day_of_week_surge.png) | ![Revenue DoW](dashboard_screenshots/21_revenue_by_day_of_week.png) |
| Rides by Day (Surge Breakdown) | Revenue by Day of Week |
| ![Temperature](dashboard_screenshots/22_demand_vs_temperature.png) | ![Distance by Hour](dashboard_screenshots/23_avg_distance_by_hour.png) |
| Demand vs Temperature | Avg Distance by Hour |

### Pricing & Correlation

| | |
|---|---|
| ![Price vs Distance](dashboard_screenshots/24_distance_vs_price_scatter.png) | ![Price/Mile](dashboard_screenshots/25_distance_vs_price_per_mile.png) |
| Distance vs Price | Distance vs Price per Mile |
| ![Correlation](dashboard_screenshots/26_correlation_heatmap.png) | ![Price Histogram](dashboard_screenshots/30_price_distribution_histogram.png) |
| Correlation Heatmap | Price Distribution |

### Product Performance

| | |
|---|---|
| ![Product Revenue](dashboard_screenshots/27_product_performance_revenue.png) | ![Product PPM](dashboard_screenshots/28_product_price_per_mile.png) |
| Top 15 Products by Revenue | Products by Price per Mile |

### Geospatial

![Boston Heatmap — activity concentration across neighborhoods](dashboard_screenshots/Screenshot%202026-05-21%20193230.png)

---

## Key Results

| Metric | Value |
|--------|-------|
| Raw data ingested | **693,071** rows from Kaggle API |
| Data quality filtering | **60,684 rows removed (8.8%)** — nulls, duplicates, IQR outliers |
| Clean batch records | **632,387** rows in DuckDB warehouse |
| Real-time events streamed | **589,142+** via Kafka |
| Kafka throughput | **930,780 messages / 720 MB** |
| Batch pipeline runtime | **54 seconds** end-to-end |
| Stream pipeline runtime | **8-13 seconds** per run |
| dbt models | **9/9 OK, 4/4 tests PASS**, 1.39s |
| Docker services | **7 containers** running concurrently |
| Dashboard charts | **31 visualizations** across 4 pages |

---

## Project Structure

```
ride-pricing-pipeline/
├── config/settings.py             # Centralized config (zero hardcoded secrets)
├── dags/
│   ├── dag_batch_pipeline.py      # Daily batch DAG (5 tasks)
│   └── dag_stream_pipeline.py     # 5-min streaming DAG (2 tasks)
├── scripts/
│   ├── fetch_kaggle_data.py       # Kaggle API download
│   ├── csv_to_landing_parquet.py  # CSV -> Landing Parquet
│   ├── landing_to_bronze.py       # Cleaning + IQR outlier removal
│   ├── bronze_to_duckdb.py        # Load into DuckDB
│   ├── run_dbt.py                 # dbt run
│   ├── kafka_producer.py          # Incremental producer (2K/run)
│   └── kafka_consumer_duckdb.py   # Consumer -> DuckDB (5K cap/run)
├── dbt_rideshare/
│   ├── models/staging/            # stg_rides view
│   ├── models/marts/              # 8 business marts
│   └── models/schema.yml          # Column tests
├── streamlit_app/
│   ├── app.py                     # Home page
│   └── pages/                     # 4 dashboard pages
├── docker-compose.yml             # 7 services
├── Dockerfile.airflow
├── Dockerfile.streamlit
├── .github/workflows/ci.yml      # CI: lint + test + docker build
└── dashboard_screenshots/         # 31 visualization PNGs
```

---

## Quick Start

```bash
# Clone and configure
git clone <repo-url> && cd ride-pricing-pipeline
cp .env.example .env  # Add KAGGLE_USERNAME and KAGGLE_KEY

# Launch all services
docker compose up -d --build

# Access
# Airflow:    http://localhost:8080  (admin/admin)
# Streamlit:  http://localhost:8501
# Kafka UI:   http://localhost:8082
```

---

**Built by Divay Behal** | Python, DuckDB, Kafka, dbt, Airflow, Streamlit, Docker
