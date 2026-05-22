"""
SPEED LAYER — Kafka Consumer -> DuckDB Live Tables.

Consumes available messages from rideshare_topic, flushes to DuckDB,
and exits. Designed for short-lived Airflow DAG runs (every 5 min).
"""

import os
import sys
import json
import time
import logging
from datetime import datetime

import duckdb
import pandas as pd
from kafka import KafkaConsumer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import (
    KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPIC,
    DUCKDB_PATH, RT_SCHEMA, RT_TABLE, WAREHOUSE_DIR,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

CONSUMER_TIMEOUT_MS = 10_000  # Stop after 10s of no new messages
FLUSH_BATCH_SIZE = 500
MAX_EVENTS_PER_RUN = 5000  # Cap per run to avoid Airflow timeout


def init_duckdb():
    WAREHOUSE_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DUCKDB_PATH))
    con.execute(f"CREATE SCHEMA IF NOT EXISTS {RT_SCHEMA}")
    con.execute(f"""
        CREATE TABLE IF NOT EXISTS {RT_SCHEMA}.{RT_TABLE} (
            id              VARCHAR,
            source          VARCHAR,
            destination     VARCHAR,
            cab_type        VARCHAR,
            name            VARCHAR,
            price           DOUBLE,
            distance        DOUBLE,
            surge_multiplier DOUBLE,
            hour            INTEGER,
            day             INTEGER,
            month           INTEGER,
            temperature     DOUBLE,
            humidity        DOUBLE,
            windspeed       DOUBLE,
            event_datetime  TIMESTAMP,
            ingested_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    con.close()


def flush_to_duckdb(records: list):
    df = pd.DataFrame(records)
    cols = ", ".join(df.columns)
    con = duckdb.connect(str(DUCKDB_PATH))
    con.execute(f"INSERT INTO {RT_SCHEMA}.{RT_TABLE} ({cols}) SELECT * FROM df")
    con.close()


def consume():
    init_duckdb()

    consumer = KafkaConsumer(
        KAFKA_TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        auto_offset_reset="latest",
        group_id="duckdb-rt-consumer",
        consumer_timeout_ms=CONSUMER_TIMEOUT_MS,
    )

    buffer = []
    total_ingested = 0

    log.info("Consumer started. Listening on '%s' (timeout=%ds)...",
             KAFKA_TOPIC, CONSUMER_TIMEOUT_MS // 1000)

    for msg in consumer:
        event = msg.value
        buffer.append({
            "id":               event.get("id"),
            "source":           event.get("source"),
            "destination":      event.get("destination"),
            "cab_type":         event.get("cab_type"),
            "name":             event.get("name"),
            "price":            event.get("price"),
            "distance":         event.get("distance"),
            "surge_multiplier": event.get("surge_multiplier"),
            "hour":             event.get("hour"),
            "day":              event.get("day"),
            "month":            event.get("month"),
            "temperature":      event.get("temperature"),
            "humidity":         event.get("humidity"),
            "windspeed":        event.get("windspeed", event.get("windSpeed")),
            "event_datetime":   datetime.now().isoformat(),
        })

        if len(buffer) >= FLUSH_BATCH_SIZE:
            flush_to_duckdb(buffer)
            total_ingested += len(buffer)
            log.info("Flushed %d events (total: %d)", len(buffer), total_ingested)
            buffer = []

        if total_ingested + len(buffer) >= MAX_EVENTS_PER_RUN:
            log.info("Hit max events cap (%d). Stopping early.", MAX_EVENTS_PER_RUN)
            break

    # Final flush on exit
    if buffer:
        flush_to_duckdb(buffer)
        total_ingested += len(buffer)

    log.info("Consumer finished. Total ingested this run: %d", total_ingested)


if __name__ == "__main__":
    consume()
