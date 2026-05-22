"""
BATCH LAYER DAG — Daily at 6 AM.

Pipeline: Kaggle CSV -> Landing Parquet -> Bronze Parquet -> DuckDB Warehouse -> dbt Marts
"""

from airflow import DAG
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta

DEFAULT_ARGS = {
    "owner": "divay",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "depends_on_past": False,
}

SCRIPTS = "/opt/airflow/scripts"

with DAG(
    dag_id="batch_pipeline",
    default_args=DEFAULT_ARGS,
    description="Lambda Batch Layer: CSV -> Landing -> Bronze -> DuckDB -> dbt Marts",
    start_date=datetime(2024, 1, 1),
    schedule="0 6 * * *",  # Daily at 6 AM
    catchup=False,
    tags=["batch", "lambda", "rideshare"],
    doc_md="""
    ## Batch Pipeline (Lambda Architecture — Batch Layer)
    Runs daily at 6 AM. Processes the full Kaggle rideshare dataset through:
    1. **Fetch** — Download CSV from Kaggle
    2. **Landing** — Convert CSV to typed Parquet (schema-on-read)
    3. **Bronze** — Clean, deduplicate, remove outliers
    4. **Warehouse** — Load bronze parquet into DuckDB `raw.rides`
    5. **Marts** — dbt transforms raw into 8 business marts
    """,
) as dag:

    fetch_kaggle = BashOperator(
        task_id="fetch_kaggle_data",
        bash_command=f"python {SCRIPTS}/fetch_kaggle_data.py",
    )

    csv_to_landing = BashOperator(
        task_id="csv_to_landing_parquet",
        bash_command=f"python {SCRIPTS}/csv_to_landing_parquet.py",
    )

    landing_to_bronze = BashOperator(
        task_id="landing_to_bronze_parquet",
        bash_command=f"python {SCRIPTS}/landing_to_bronze.py",
    )

    bronze_to_duckdb = BashOperator(
        task_id="bronze_to_duckdb",
        bash_command=f"python {SCRIPTS}/bronze_to_duckdb.py",
    )

    run_dbt = BashOperator(
        task_id="run_dbt_models",
        bash_command=f"python {SCRIPTS}/run_dbt.py",
    )

    fetch_kaggle >> csv_to_landing >> landing_to_bronze >> bronze_to_duckdb >> run_dbt
