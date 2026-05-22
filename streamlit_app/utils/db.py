"""DuckDB connection helper for Streamlit dashboards — short-lived connections."""

import os
import duckdb
import pandas as pd

DUCKDB_PATH = os.getenv("DUCKDB_PATH", "/opt/airflow/data/warehouse/ridesdb.duckdb")


def query(sql: str, params=None) -> pd.DataFrame:
    """Open a fresh read-only connection per query to avoid blocking writers."""
    con = duckdb.connect(DUCKDB_PATH, read_only=True)
    try:
        return con.execute(sql, params or []).fetchdf()
    finally:
        con.close()


def table_exists(schema: str, table: str) -> bool:
    """Check if a table exists in DuckDB."""
    try:
        result = query(
            "SELECT count(*) as cnt FROM information_schema.tables "
            "WHERE table_schema = ? AND table_name = ?",
            [schema, table],
        )
        return result["cnt"].iloc[0] > 0
    except Exception:
        return False
