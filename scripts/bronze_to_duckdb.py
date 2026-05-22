"""
STEP 4 — Load Bronze Parquet into DuckDB warehouse (raw schema).

/data/bronze/rides.parquet -> DuckDB ridesdb.duckdb :: raw.rides
"""

import os
import sys
import logging

import duckdb

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import BRONZE_DIR, BRONZE_PARQUET, DUCKDB_PATH, RAW_SCHEMA, RAW_TABLE, WAREHOUSE_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

PARQUET_PATH = BRONZE_DIR / BRONZE_PARQUET


def load():
    WAREHOUSE_DIR.mkdir(parents=True, exist_ok=True)

    log.info("Connecting to DuckDB: %s", DUCKDB_PATH)
    con = duckdb.connect(str(DUCKDB_PATH))

    # Create schema
    con.execute(f"CREATE SCHEMA IF NOT EXISTS {RAW_SCHEMA}")

    # Load parquet into raw.rides (full replace for batch)
    log.info("Loading %s into %s.%s ...", PARQUET_PATH, RAW_SCHEMA, RAW_TABLE)
    con.execute(f"""
        CREATE OR REPLACE TABLE {RAW_SCHEMA}.{RAW_TABLE} AS
        SELECT * FROM read_parquet('{PARQUET_PATH}')
    """)

    row_count = con.execute(f"SELECT COUNT(*) FROM {RAW_SCHEMA}.{RAW_TABLE}").fetchone()[0]
    log.info("Loaded %d rows into %s.%s", row_count, RAW_SCHEMA, RAW_TABLE)

    con.close()


if __name__ == "__main__":
    load()
