"""Tests for centralized configuration."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_settings_import():
    from config.settings import DUCKDB_PATH, KAFKA_TOPIC, LANDING_DIR
    assert DUCKDB_PATH.endswith(".duckdb")
    assert len(KAFKA_TOPIC) > 0
    assert "landing" in str(LANDING_DIR)


def test_env_override():
    os.environ["KAFKA_TOPIC"] = "test_topic"
    # Re-import to pick up env change
    import importlib
    from config import settings
    importlib.reload(settings)
    assert settings.KAFKA_TOPIC == "test_topic"
    # Cleanup
    del os.environ["KAFKA_TOPIC"]
