"""
STEP 5 — Run dbt transformations: raw.rides -> 8 business marts.
"""

import os
import sys
import logging
import subprocess

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import DBT_PROJECT_DIR, DBT_PROFILES_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


def run_dbt():
    log.info("Running dbt from %s", DBT_PROJECT_DIR)

    result = subprocess.run(
        [
            "dbt", "run",
            "--project-dir", str(DBT_PROJECT_DIR),
            "--profiles-dir", str(DBT_PROFILES_DIR),
        ],
        capture_output=True,
        text=True,
    )

    log.info("dbt stdout:\n%s", result.stdout)
    if result.returncode != 0:
        log.error("dbt stderr:\n%s", result.stderr)
        sys.exit(result.returncode)

    log.info("dbt run complete.")


if __name__ == "__main__":
    run_dbt()
