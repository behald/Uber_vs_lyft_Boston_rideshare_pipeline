"""
STEP 3 — Landing Parquet -> Bronze Parquet (cleaned, validated).

Transformations:
  - Drop rows where price is null
  - Remove duplicate rows
  - Cast unix timestamp to proper datetime
  - Filter price outliers via IQR
  - Drop unnecessary columns
"""

import os
import sys
import logging

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import LANDING_DIR, BRONZE_DIR, LANDING_PARQUET, BRONZE_PARQUET

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

INPUT = LANDING_DIR / LANDING_PARQUET
OUTPUT = BRONZE_DIR / BRONZE_PARQUET

# Columns to keep in bronze layer
KEEP_COLS = [
    "id", "timestamp", "hour", "day", "month", "datetime", "timezone",
    "source", "destination", "cab_type", "product_id", "name",
    "price", "distance", "surge_multiplier",
    "latitude", "longitude",
    "temperature", "apparenttemperature",
    "short_summary", "long_summary",
    "humidity", "windspeed", "visibility", "pressure",
    "cloudcover", "precipintensity", "precipprobability",
    "ozone", "moonphase", "uvindex",
]


def remove_outliers_iqr(df: pd.DataFrame, col: str) -> pd.DataFrame:
    q1 = df[col].quantile(0.25)
    q3 = df[col].quantile(0.75)
    iqr = q3 - q1
    lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    before = len(df)
    df = df[(df[col] >= lower) & (df[col] <= upper)]
    log.info("IQR filter '%s': removed %d rows (%.1f%%)",
             col, before - len(df), (before - len(df)) / before * 100)
    return df


def transform():
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)

    log.info("Reading landing parquet: %s", INPUT)
    df = pd.read_parquet(str(INPUT))
    log.info("Landing rows: %d", len(df))

    # 1. Drop null prices
    before = len(df)
    df = df.dropna(subset=["price"])
    log.info("Dropped %d rows with null price", before - len(df))

    # 2. Deduplicate
    before = len(df)
    df = df.drop_duplicates()
    log.info("Dropped %d duplicate rows", before - len(df))

    # 3. IQR outlier removal on price
    df = remove_outliers_iqr(df, "price")

    # 4. Convert unix timestamp -> datetime column
    if "timestamp" in df.columns:
        df["event_datetime"] = pd.to_datetime(df["timestamp"], unit="s", errors="coerce")

    # 5. Keep only relevant columns (+ event_datetime)
    available = [c for c in KEEP_COLS if c in df.columns] + ["event_datetime"]
    df = df[available]

    # 6. Write bronze parquet
    table = pa.Table.from_pandas(df, preserve_index=False)
    pq.write_table(table, str(OUTPUT), compression="snappy")

    log.info("Bronze parquet written -> %s (%d rows, %.1f MB)",
             OUTPUT, len(df), OUTPUT.stat().st_size / 1e6)


if __name__ == "__main__":
    transform()
