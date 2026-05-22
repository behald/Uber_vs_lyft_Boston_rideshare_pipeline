"""
SPEED LAYER — Incremental Kafka Producer.

Each run sends MAX_EVENTS_PER_RUN events from the bronze parquet, starting
from the last saved offset. Designed to run every 5 minutes via Airflow.
"""

import os
import sys
import json
import logging

import pandas as pd
from kafka import KafkaProducer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPIC, BRONZE_DIR, BRONZE_PARQUET

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

OFFSET_FILE = "/tmp/kafka_producer_offset.json"
MAX_EVENTS_PER_RUN = 2000  # Send 2000 events per DAG run, then exit


def load_offset() -> int:
    if os.path.exists(OFFSET_FILE):
        with open(OFFSET_FILE) as f:
            return json.load(f).get("offset", 0)
    return 0


def save_offset(offset: int):
    with open(OFFSET_FILE, "w") as f:
        json.dump({"offset": offset}, f)


def produce():
    parquet_path = BRONZE_DIR / BRONZE_PARQUET
    log.info("Loading data from %s", parquet_path)
    df = pd.read_parquet(str(parquet_path))

    start_offset = load_offset()
    if start_offset >= len(df):
        log.info("All rows sent. Resetting offset to 0.")
        start_offset = 0

    end_offset = min(start_offset + MAX_EVENTS_PER_RUN, len(df))
    chunk = df.iloc[start_offset:end_offset]

    log.info("Sending rows [%d:%d] of %d total", start_offset, end_offset, len(df))

    producer = KafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
    )

    sent = 0
    for _, row in chunk.iterrows():
        producer.send(KAFKA_TOPIC, row.to_dict())
        sent += 1
        if sent % 500 == 0:
            log.info("Sent %d / %d events", sent, len(chunk))

    producer.flush()
    save_offset(end_offset)

    log.info("Producer done. Sent %d events. Next offset: %d", sent, end_offset)


if __name__ == "__main__":
    produce()
