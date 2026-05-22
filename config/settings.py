"""Centralized configuration — all values from env vars, zero hardcoded secrets."""

import os
from pathlib import Path

# === Project Paths ===
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", "/opt/airflow/data"))
LANDING_DIR = DATA_DIR / "landing"
BRONZE_DIR = DATA_DIR / "bronze"
WAREHOUSE_DIR = DATA_DIR / "warehouse"

# === DuckDB ===
DUCKDB_PATH = os.getenv("DUCKDB_PATH", str(WAREHOUSE_DIR / "ridesdb.duckdb"))

# === Kaggle ===
KAGGLE_DATASET = "brllrb/uber-and-lyft-dataset-boston-ma"
KAGGLE_FILE = "rideshare_kaggle.csv"

# === Kafka ===
KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "rideshare_topic")

# === Parquet file names ===
LANDING_PARQUET = "rides.parquet"
BRONZE_PARQUET = "rides.parquet"

# === DuckDB schema/table names ===
RAW_SCHEMA = "raw"
RAW_TABLE = "rides"
RT_SCHEMA = "realtime"
RT_TABLE = "rides_rt_clean"

# === dbt ===
DBT_PROJECT_DIR = PROJECT_ROOT / "dbt_rideshare"
DBT_PROFILES_DIR = DBT_PROJECT_DIR
