.PHONY: up down build logs ps init test lint clean dbt-run dbt-test

# ─── Docker ──────────────────────────────────────────────────
up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build --no-cache

logs:
	docker compose logs -f

ps:
	docker compose ps

# ─── Airflow init (first time only) ─────────────────────────
init:
	docker compose exec airflow-webserver airflow db init
	docker compose exec airflow-webserver airflow users create \
		--username admin --password admin \
		--firstname Admin --lastname User \
		--role Admin --email admin@example.com
	@echo "Airflow ready at http://localhost:8080 (admin/admin)"

# ─── Batch Pipeline (manual trigger) ────────────────────────
batch-run:
	docker compose exec airflow-scheduler python /opt/airflow/scripts/fetch_kaggle_data.py
	docker compose exec airflow-scheduler python /opt/airflow/scripts/csv_to_landing_parquet.py
	docker compose exec airflow-scheduler python /opt/airflow/scripts/landing_to_bronze.py
	docker compose exec airflow-scheduler python /opt/airflow/scripts/bronze_to_duckdb.py
	docker compose exec airflow-scheduler python /opt/airflow/scripts/run_dbt.py

# ─── Speed Layer ─────────────────────────────────────────────
stream-producer:
	docker compose exec airflow-scheduler python /opt/airflow/scripts/kafka_producer.py

stream-consumer:
	docker compose exec airflow-scheduler python /opt/airflow/scripts/kafka_consumer_duckdb.py

# ─── dbt ─────────────────────────────────────────────────────
dbt-run:
	docker compose exec airflow-scheduler dbt run \
		--project-dir /opt/airflow/dbt_rideshare \
		--profiles-dir /opt/airflow/dbt_rideshare

dbt-test:
	docker compose exec airflow-scheduler dbt test \
		--project-dir /opt/airflow/dbt_rideshare \
		--profiles-dir /opt/airflow/dbt_rideshare

dbt-docs:
	docker compose exec airflow-scheduler dbt docs generate \
		--project-dir /opt/airflow/dbt_rideshare \
		--profiles-dir /opt/airflow/dbt_rideshare

# ─── Testing & Linting ──────────────────────────────────────
test:
	python -m pytest tests/ -v --tb=short

lint:
	ruff check scripts/ dags/ streamlit_app/ tests/

# ─── Cleanup ─────────────────────────────────────────────────
clean:
	docker compose down -v --remove-orphans
	rm -rf data/landing/*.parquet data/bronze/*.parquet data/warehouse/*.duckdb
	rm -rf dbt_rideshare/target dbt_rideshare/dbt_packages

# ─── Access UIs ──────────────────────────────────────────────
urls:
	@echo "Airflow:     http://localhost:8080  (admin/admin)"
	@echo "Streamlit:   http://localhost:8501"
	@echo "Kafka UI:    http://localhost:8082"
