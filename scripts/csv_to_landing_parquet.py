"""
STEP 2 — Convert raw CSV to Landing Parquet (schema-on-read, no transforms).

/data/raw/rideshare_kaggle.csv -> /data/landing/rides.parquet
"""

import os
import sys
import logging

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import DATA_DIR, LANDING_DIR, LANDING_PARQUET, KAGGLE_FILE

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

RAW_CSV = DATA_DIR / "raw" / KAGGLE_FILE
OUTPUT = LANDING_DIR / LANDING_PARQUET

# Explicit schema for type safety
DTYPE_MAP = {
    "id": "str",
    "timestamp": "float64",
    "hour": "float64",
    "day": "float64",
    "month": "float64",
    "datetime": "str",
    "timezone": "str",
    "source": "str",
    "destination": "str",
    "cab_type": "str",
    "product_id": "str",
    "name": "str",
    "price": "float64",
    "distance": "float64",
    "surge_multiplier": "float64",
    "latitude": "float64",
    "longitude": "float64",
    "temperature": "float64",
    "apparentTemperature": "float64",
    "short_summary": "str",
    "long_summary": "str",
    "precipIntensity": "float64",
    "precipProbability": "float64",
    "humidity": "float64",
    "windSpeed": "float64",
    "windGust": "float64",
    "visibility": "float64",
    "pressure": "float64",
    "windBearing": "float64",
    "cloudCover": "float64",
    "uvIndex": "float64",
    "ozone": "float64",
    "moonPhase": "float64",
}


def convert():
    LANDING_DIR.mkdir(parents=True, exist_ok=True)

    log.info("Reading raw CSV: %s", RAW_CSV)
    df = pd.read_csv(str(RAW_CSV), dtype={k: v for k, v in DTYPE_MAP.items()})

    # Standardize column names early
    df.columns = [c.strip().replace(" ", "_").replace(".", "_").lower() for c in df.columns]

    log.info("Raw CSV rows: %d, columns: %d", len(df), len(df.columns))

    table = pa.Table.from_pandas(df, preserve_index=False)
    pq.write_table(table, str(OUTPUT), compression="snappy")

    log.info("Landing parquet written -> %s (%.1f MB)",
             OUTPUT, OUTPUT.stat().st_size / 1e6)


if __name__ == "__main__":
    convert()
