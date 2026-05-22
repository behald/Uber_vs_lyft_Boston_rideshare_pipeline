"""Tests for DuckDB warehouse operations."""

import os
import tempfile

import duckdb
import pandas as pd
import pytest


@pytest.fixture
def tmp_db():
    """Create a temporary DuckDB database for testing."""
    with tempfile.NamedTemporaryFile(suffix=".duckdb", delete=False) as f:
        path = f.name
    yield path
    os.unlink(path)


def test_schema_creation(tmp_db):
    con = duckdb.connect(tmp_db)
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    con.execute("CREATE SCHEMA IF NOT EXISTS realtime")
    schemas = con.execute(
        "SELECT schema_name FROM information_schema.schemata"
    ).fetchdf()
    assert "raw" in schemas["schema_name"].values
    assert "realtime" in schemas["schema_name"].values
    con.close()


def test_parquet_to_duckdb(tmp_db):
    # Create test parquet
    df = pd.DataFrame({
        "id": ["r1", "r2"],
        "price": [10.0, 20.0],
        "source": ["A", "B"],
    })
    with tempfile.NamedTemporaryFile(suffix=".parquet", delete=False) as f:
        parquet_path = f.name
    df.to_parquet(parquet_path)

    con = duckdb.connect(tmp_db)
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    con.execute(f"""
        CREATE TABLE raw.rides AS
        SELECT * FROM read_parquet('{parquet_path}')
    """)

    result = con.execute("SELECT count(*) FROM raw.rides").fetchone()[0]
    assert result == 2
    con.close()
    os.unlink(parquet_path)


def test_realtime_table_insert(tmp_db):
    con = duckdb.connect(tmp_db)
    con.execute("CREATE SCHEMA IF NOT EXISTS realtime")
    con.execute("""
        CREATE TABLE realtime.rides_rt_clean (
            source VARCHAR,
            price DOUBLE,
            ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    df = pd.DataFrame({"source": ["X", "Y"], "price": [5.0, 15.0]})
    con.execute("INSERT INTO realtime.rides_rt_clean (source, price) SELECT * FROM df")

    count = con.execute("SELECT count(*) FROM realtime.rides_rt_clean").fetchone()[0]
    assert count == 2
    con.close()
