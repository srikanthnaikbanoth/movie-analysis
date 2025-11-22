from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List

import pandas as pd
import requests
from airflow.decorators import dag, task
from airflow.exceptions import AirflowSkipException

try:  # Older Airflow exports get_current_context via operators.python
    from airflow.operators.python import get_current_context
except ImportError:  # Newer versions keep it in airflow.utils.context
    from airflow.utils.context import get_current_context

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.db import session_scope
from app.models import PredictionRun


def _default_data_root() -> Path:
    repo_data = Path(__file__).resolve().parents[1] / "data"
    if repo_data.exists():
        return repo_data
    airflow_home = Path(os.getenv("AIRFLOW_HOME", "/opt/airflow"))
    return airflow_home / "data"


DATA_ROOT = Path(os.getenv("AIRFLOW_DATA_HOME", _default_data_root()))
GOOD_DATA_FOLDER = DATA_ROOT / "good-data"
PROCESSED_DATA_FOLDER = DATA_ROOT / "processed-data"
MANIFEST_PATH = PROCESSED_DATA_FOLDER / "prediction_manifest.json"

FASTAPI_URL = os.getenv("PREDICTION_API_URL", "http://api:8000/predict")
MAX_FILES_PER_RUN = int(os.getenv("PREDICTION_MAX_FILES", "3"))
REQUIRED_COLUMNS = ["overview", "vote_average", "vote_count"]


def _load_manifest() -> Dict[str, Dict[str, str]]:
    if MANIFEST_PATH.exists():
        try:
            return json.loads(MANIFEST_PATH.read_text())
        except json.JSONDecodeError:
            return {}
    return {}


def _save_manifest(manifest: Dict[str, Dict[str, str]]):
    PROCESSED_DATA_FOLDER.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2))


def _load_dataframe(file_path: Path) -> pd.DataFrame:
    if file_path.suffix.lower() == ".xlsx":
        return pd.read_excel(file_path)
    return pd.read_csv(file_path)


@dag(
    dag_id="movie_prediction_job",
    start_date=datetime(2023, 1, 1),
    schedule_interval="*/2 * * * *",
    catchup=False,
    tags=["prediction", "api"],
)
def prediction_dag():
    GOOD_DATA_FOLDER.mkdir(parents=True, exist_ok=True)
    PROCESSED_DATA_FOLDER.mkdir(parents=True, exist_ok=True)

    @task
    def check_for_new_data() -> List[str]:
        """Check if there are any new ingested files in good-data folder."""
        manifest = _load_manifest()
        candidates = list(GOOD_DATA_FOLDER.glob("*.csv")) + list(GOOD_DATA_FOLDER.glob("*.xlsx"))
        new_files = []
        for file_path in candidates:
            key = str(file_path)
            if key not in manifest:
                new_files.append(file_path)
        if not new_files:
            raise AirflowSkipException("No newly ingested files found.")
        new_files.sort(key=lambda p: p.stat().st_mtime)
        selected = [str(p) for p in new_files[:MAX_FILES_PER_RUN]]
        print(f"Found {len(new_files)} new files; processing {len(selected)} this run.")
        return selected

    @task
    def make_predictions(file_paths: List[str]):
        """Read files and make API calls to model service for predictions."""
        if not file_paths:
            print("No files received. Skipping.")
            return

        manifest = _load_manifest()
        stats_payload = []
        ctx = get_current_context()

        for file_path in file_paths:
            path_obj = Path(file_path)
            try:
                df = _load_dataframe(path_obj)
            except Exception as exc:
                print(f"Failed to read {path_obj.name}: {exc}")
                stats_payload.append(
                    {
                        "file_name": path_obj.name,
                        "rows_predicted": 0,
                        "status": "failed",
                        "error_message": str(exc),
                        "api_latency_ms": None,
                        "request_count": 0,
                    }
                )
                continue

            if not set(REQUIRED_COLUMNS).issubset(df.columns):
                message = f"Missing required columns in {path_obj.name}."
                stats_payload.append(
                    {
                        "file_name": path_obj.name,
                        "rows_predicted": 0,
                        "status": "failed",
                        "error_message": message,
                        "api_latency_ms": None,
                        "request_count": 0,
                    }
                )
                continue

            records = df[REQUIRED_COLUMNS].to_dict(orient="records")
            request_payload = {
                "source": "scheduled",
                "file_name": path_obj.name,
                "records": records,
            }
            start = time.perf_counter()
            try:
                response = requests.post(FASTAPI_URL, json=request_payload, timeout=60)
                latency_ms = round((time.perf_counter() - start) * 1000, 2)
                if response.status_code != 200:
                    stats_payload.append(
                        {
                            "file_name": path_obj.name,
                            "rows_predicted": 0,
                            "status": "failed",
                            "error_message": response.text,
                            "api_latency_ms": latency_ms,
                            "request_count": 1,
                        }
                    )
                    continue
                body = response.json()
                predictions = body.get("predictions", [])
                manifest[str(path_obj)] = {
                    "processed_at": datetime.utcnow().isoformat(),
                    "request_id": body.get("request_id"),
                }
                stats_payload.append(
                    {
                        "file_name": path_obj.name,
                        "rows_predicted": len(predictions),
                        "status": "success",
                        "error_message": None,
                        "api_latency_ms": latency_ms,
                        "request_count": 1,
                    }
                )
            except requests.exceptions.RequestException as exc:
                stats_payload.append(
                    {
                        "file_name": path_obj.name,
                        "rows_predicted": 0,
                        "status": "failed",
                        "error_message": str(exc),
                        "api_latency_ms": None,
                        "request_count": 1,
                    }
                )

        _save_manifest(manifest)

        with session_scope() as session:
            for stat in stats_payload:
                session.add(
                    PredictionRun(
                        dag_run_id=ctx["dag_run"].run_id,
                        file_name=stat["file_name"],
                        rows_predicted=stat["rows_predicted"],
                        source="scheduled",
                        status=stat["status"],
                        error_message=stat["error_message"],
                        api_latency_ms=stat["api_latency_ms"],
                        request_count=stat["request_count"],
                        payload=stat,
                    )
                )

    new_files = check_for_new_data()
    make_predictions(new_files)


prediction_dag()


