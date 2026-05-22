"""
STEP 1 — Fetch Kaggle dataset to local landing zone as CSV.

Kaggle Dataset -> /data/raw/rideshare_kaggle.csv
"""

import os
import sys
import logging
import tempfile
import shutil

from kaggle.api.kaggle_api_extended import KaggleApi

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import KAGGLE_DATASET, KAGGLE_FILE, DATA_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

RAW_DIR = DATA_DIR / "raw"


def ensure_kaggle_creds():
    """Write kaggle.json from env vars if it doesn't exist."""
    import json
    kaggle_dir = os.path.expanduser("~/.kaggle")
    kaggle_json = os.path.join(kaggle_dir, "kaggle.json")
    if not os.path.exists(kaggle_json):
        username = os.getenv("KAGGLE_USERNAME")
        key = os.getenv("KAGGLE_KEY")
        if username and key:
            os.makedirs(kaggle_dir, exist_ok=True)
            with open(kaggle_json, "w") as f:
                json.dump({"username": username, "key": key}, f)
            os.chmod(kaggle_json, 0o600)
            log.info("Created kaggle.json from env vars")


def fetch():
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    ensure_kaggle_creds()

    api = KaggleApi()
    api.authenticate()

    with tempfile.TemporaryDirectory() as tmp:
        log.info("Downloading %s from Kaggle...", KAGGLE_DATASET)
        api.dataset_download_files(KAGGLE_DATASET, path=tmp, unzip=True)

        src = os.path.join(tmp, KAGGLE_FILE)
        if not os.path.exists(src):
            log.error("Expected file not found: %s", src)
            sys.exit(1)

        dest = str(RAW_DIR / KAGGLE_FILE)
        shutil.move(src, dest)
        log.info("Saved raw CSV -> %s", dest)


if __name__ == "__main__":
    fetch()
