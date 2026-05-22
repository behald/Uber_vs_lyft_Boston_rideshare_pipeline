"""Tests for landing and bronze parquet transformations."""

import pandas as pd
import numpy as np
import pytest


@pytest.fixture
def raw_df():
    """Simulate raw rideshare CSV data."""
    return pd.DataFrame({
        "id": ["r1", "r2", "r3", "r4", "r5", "r5"],
        "timestamp": [1543284000] * 6,
        "hour": [8, 17, 12, 22, 8, 8],
        "day": [1, 1, 1, 1, 1, 1],
        "month": [11, 11, 11, 11, 11, 11],
        "source": ["A", "B", "C", "D", "A", "A"],
        "destination": ["B", "C", "D", "A", "B", "B"],
        "cab_type": ["Uber", "Lyft", "Uber", "Lyft", "Uber", "Uber"],
        "name": ["UberX", "Lyft", "UberXL", "Lyft XL", "UberX", "UberX"],
        "price": [12.5, None, 25.0, 300.0, 15.0, 15.0],  # None + outlier + dupe
        "distance": [2.5, 3.0, 5.0, 1.0, 3.5, 3.5],
        "surge_multiplier": [1.0, 1.0, 2.0, 1.5, 1.0, 1.0],
        "temperature": [45.0, 45.0, 45.0, 45.0, 45.0, 45.0],
        "humidity": [0.7, 0.7, 0.7, 0.7, 0.7, 0.7],
    })


def test_null_price_removal(raw_df):
    cleaned = raw_df.dropna(subset=["price"])
    assert cleaned["price"].isna().sum() == 0
    assert len(cleaned) == 5  # removed 1 null


def test_deduplication(raw_df):
    cleaned = raw_df.dropna(subset=["price"]).drop_duplicates()
    assert len(cleaned) == 4  # removed 1 dupe


def test_iqr_outlier_removal(raw_df):
    df = raw_df.dropna(subset=["price"]).drop_duplicates()
    q1 = df["price"].quantile(0.25)
    q3 = df["price"].quantile(0.75)
    iqr = q3 - q1
    lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    filtered = df[(df["price"] >= lower) & (df["price"] <= upper)]
    # $300 outlier should be removed
    assert filtered["price"].max() < 300


def test_column_normalization(raw_df):
    raw_df.columns = [c.strip().replace(" ", "_").replace(".", "_").lower() for c in raw_df.columns]
    for col in raw_df.columns:
        assert col == col.lower()
        assert " " not in col
        assert "." not in col


def test_timestamp_conversion(raw_df):
    df = raw_df.copy()
    df["event_datetime"] = pd.to_datetime(df["timestamp"], unit="s", errors="coerce")
    assert df["event_datetime"].notna().all()
    assert df["event_datetime"].iloc[0].year == 2018
