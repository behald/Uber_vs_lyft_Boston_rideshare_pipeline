"""
SPEED LAYER DAG — Real-time processing every 5 minutes.

Each run:
  1. Producer sends 2000 events from bronze parquet -> Kafka
  2. Consumer reads all available Kafka messages -> DuckDB live tables
"""

from airflow import DAG
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta

DEFAULT_ARGS = {
    "owner": "divay",
    "retries": 1,
    "retry_delay": timedelta(minutes=1),
}

SCRIPTS = "/opt/airflow/scripts"

with DAG(
    dag_id="stream_pipeline",
    default_args=DEFAULT_ARGS,
    description="Lambda Speed Layer: Kafka producer/consumer -> DuckDB real-time tables",
    start_date=datetime(2024, 1, 1),
    schedule="*/5 * * * *",  # Every 5 minutes
    catchup=False,
    tags=["streaming", "lambda", "kafka", "rideshare"],
    doc_md="""
    ## Speed Layer (Lambda Architecture)
    Runs every 5 minutes:
    1. **Producer** — Sends 2000 events from bronze parquet to Kafka (incremental offset)
    2. **Consumer** — Drains Kafka topic into DuckDB `realtime.rides_rt_clean`
    """,
) as dag:

    producer = BashOperator(
        task_id="kafka_producer",
        bash_command=f"python {SCRIPTS}/kafka_producer.py",
        execution_timeout=timedelta(minutes=3),
    )

    consumer = BashOperator(
        task_id="kafka_consumer_duckdb",
        bash_command=f"python {SCRIPTS}/kafka_consumer_duckdb.py",
        execution_timeout=timedelta(minutes=3),
    )

    producer >> consumer
