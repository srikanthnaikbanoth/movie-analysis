from __future__ import annotations

import json
import os
import random
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import requests
from airflow.decorators import dag, task
from airflow.exceptions import AirflowSkipException

try:  # Airflow<2.5 exposes get_current_context via operators.python
    from airflow.operators.python import get_current_context
except ImportError:  # Fallback for newer Airflow releases
    from airflow.utils.context import get_current_context
from airflow.utils.task_group import TaskGroup

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.db import session_scope
from app.models import DataQualityIssue, IngestionRun
from app.validation import run_validation_suite


def _default_data_root() -> Path:
    repo_data = Path(__file__).resolve().parents[1] / "data"
    if repo_data.exists():
        return repo_data
    airflow_home = Path(os.getenv("AIRFLOW_HOME", "/opt/airflow"))
    return airflow_home / "data"


DATA_ROOT = Path(os.getenv("AIRFLOW_DATA_HOME", _default_data_root()))
RAW_DATA_FOLDER = DATA_ROOT / "raw-data"
GOOD_DATA_FOLDER = DATA_ROOT / "good-data"
BAD_DATA_FOLDER = DATA_ROOT / "bad-data"
INGESTED_ARCHIVE_FOLDER = DATA_ROOT / "ingested-archive"
VALIDATION_REPORTS_FOLDER = DATA_ROOT / "validation-reports"


# ═══════════════════════════════════════════════════════════════════════════
# UTILITY FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════


# ═══════════════════════════════════════════════════════════════════════════
# UTILITY FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════

def _load_dataframe(file_path: Path) -> pd.DataFrame:
    """Load dataframe from CSV or Excel file."""
    if file_path.suffix.lower() == ".xlsx":
        return pd.read_excel(file_path)
    return pd.read_csv(file_path)


def _write_dataframe(df: pd.DataFrame, destination: Path) -> None:
    """Write dataframe to CSV or Excel file."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.suffix.lower() == ".xlsx":
        df.to_excel(destination, index=False)
    else:
        df.to_csv(destination, index=False)


def _report_link(report_path: Path) -> str:
    """Generate URL link for validation report."""
    base_url = os.getenv("VALIDATION_REPORT_BASE_URL")
    if base_url:
        return f"{base_url.rstrip('/')}/{report_path.name}"
    return str(report_path)


def _send_teams_alert(summary: Dict[str, Any]) -> None:
    webhook = os.getenv("TEAMS_WEBHOOK_URL")
    if not webhook:
        print("TEAMS_WEBHOOK_URL not set; skipping Teams alert. Summary:", json.dumps(summary, indent=2))
        return
    
    # Professional formatted message for Teams
    criticality_indicator = {
        "high": "HIGH",
        "medium": "MEDIUM", 
        "low": "LOW"
    }.get(summary['criticality'].lower(), "UNKNOWN")
    
    # Calculate percentage
    pct = (summary['invalid_rows'] / summary['total_rows'] * 100) if summary['total_rows'] > 0 else 0
    
    # Format report URL
    report_url = summary['report_url']
    report_filename = Path(report_url).name
    
    # Create HTTP URL for clickable link (assumes report server running on port 8888)
    http_url = f"http://localhost:8888/{report_filename}"
    
    # Also create file path for reference
    windows_path = f"C:\\Users\\saira\\Desktop\\movie-popularity-predictorr\\data\\validation-reports\\{report_filename}"
    
    # Check if this is a Power Automate webhook (contains powerplatform.com)
    is_power_automate = 'powerplatform.com' in webhook
    
    if is_power_automate:
        # Power Automate format - simple JSON payload with HTTP URL
        payload = {
            "criticality": criticality_indicator,
            "fileName": summary['file_name'],
            "status": "FAILED",
            "totalRows": summary['total_rows'],
            "invalidRows": summary['invalid_rows'],
            "failureRate": f"{pct:.1f}%",
            "reportUrl": http_url,
            "reportFileName": report_filename,
            "reportFolder": "data\\validation-reports"
        }
    else:
        # MessageCard format for native Teams webhooks with clickable links
        payload = {
            "@type": "MessageCard",
            "@context": "https://schema.org/extensions",
            "themeColor": "FF0000" if summary['criticality'].lower() == "high" else ("FFA500" if summary['criticality'].lower() == "medium" else "00FF00"),
            "summary": f"Data Quality Alert - {criticality_indicator}",
            "sections": [
                {
                    "activityTitle": "Data Quality Alert",
                    "activitySubtitle": f"Criticality: {criticality_indicator}",
                    "facts": [
                        {"name": "File Name", "value": summary['file_name']},
                        {"name": "Validation Status", "value": "FAILED"},
                        {"name": "Total Rows", "value": str(summary['total_rows'])},
                        {"name": "Invalid Rows", "value": str(summary['invalid_rows'])},
                        {"name": "Failure Rate", "value": f"{pct:.1f}%"}
                    ],
                    "markdown": True
                }
            ],
            "potentialAction": [
                {
                    "@type": "OpenUri",
                    "name": "View Validation Report",
                    "targets": [
                        {"os": "default", "uri": windows_path}
                    ]
                }
            ]
        }
    
    try:
        print(f"Sending Teams alert for {summary['file_name']} with criticality {summary['criticality']}...")
        response = requests.post(webhook, json=payload, timeout=10)
        print(f"Response status: {response.status_code}")
        response.raise_for_status()
        print(f"✅ Teams alert sent successfully!")
    except Exception as exc:
        print(f"❌ Warning: failed to send Teams alert: {exc}")
        import traceback
        traceback.print_exc()


# ═══════════════════════════════════════════════════════════════════════════
# AIRFLOW DAG DEFINITION
# ═══════════════════════════════════════════════════════════════════════════

@dag(
    dag_id="movie_data_ingestion_pipeline",
    start_date=datetime(2023, 1, 1),
    schedule_interval="*/1 * * * *",
    catchup=False,
    tags=["data_pipeline", "ingestion"],
)
def data_ingestion_dag():
    RAW_DATA_FOLDER.mkdir(parents=True, exist_ok=True)
    GOOD_DATA_FOLDER.mkdir(parents=True, exist_ok=True)
    BAD_DATA_FOLDER.mkdir(parents=True, exist_ok=True)
    INGESTED_ARCHIVE_FOLDER.mkdir(parents=True, exist_ok=True)
    VALIDATION_REPORTS_FOLDER.mkdir(parents=True, exist_ok=True)

    @task
    def read_data() -> str:
        """Read one file randomly from raw-data folder and return the file path."""
        files = list(RAW_DATA_FOLDER.glob("*.csv")) + list(RAW_DATA_FOLDER.glob("*.xlsx"))
        if not files:
            raise AirflowSkipException("No new files in raw-data. Skipping run.")
        chosen = random.choice(files)
        print(f"Selected {chosen} for validation.")
        return str(chosen)

    @task
    def validate_data(file_path: str) -> Dict[str, Any]:
        """
        Validate data using Great Expectations validation module.
        
        This task uses app/validation.py to run all validation rules
        and generate a comprehensive validation report.
        """
        ctx = get_current_context()
        df = _load_dataframe(Path(file_path))
        
        # Run validation suite from app/validation.py
        validation_result = run_validation_suite(
            df=df,
            file_name=Path(file_path).name,
            output_folder=VALIDATION_REPORTS_FOLDER,
        )
        
        # Add DAG context information and original file path
        validation_result["file_path"] = file_path
        
        # Handle report path safely
        report_path = validation_result.get("report_path")
        if report_path:
            validation_result["report_url"] = _report_link(Path(report_path))
        else:
            validation_result["report_url"] = "Report generation failed"
            
        validation_result["dag_run_id"] = ctx["dag_run"].run_id
        validation_result["task_id"] = ctx["task_instance"].task_id
        
        return validation_result

    @task
    def save_statistics(validation_summary: Dict[str, Any]) -> int:
        with session_scope() as session:
            run = IngestionRun(
                dag_run_id=validation_summary["dag_run_id"],
                task_id=validation_summary["task_id"],
                file_name=validation_summary["file_name"],
                total_rows=validation_summary["total_rows"],
                valid_rows=validation_summary["valid_rows"],
                invalid_rows=validation_summary["invalid_rows"],
                criticality=validation_summary["criticality"],
                status=validation_summary["status"],
                validation_report_url=validation_summary["report_url"],
                detected_issues=validation_summary["issues"],
            )
            session.add(run)
            session.flush()
            run_id = run.id
        return run_id

    @task
    def save_data_errors(validation_summary: Dict[str, Any], ingestion_run_id: int):
        issues = validation_summary["issues"]
        if not issues:
            print("No data quality issues to persist.")
            return
        with session_scope() as session:
            for issue in issues:
                session.add(
                    DataQualityIssue(
                        ingestion_run_id=ingestion_run_id,
                        issue_type=issue["issue_type"],
                        severity=issue["severity"],
                        affected_columns=issue["issue_type"],
                        occurrences=issue["affected_rows"],
                        sample_values={"percentage": issue["percentage"]},
                    )
                )

    @task
    def send_alerts(validation_summary: Dict[str, Any]):
        if validation_summary["invalid_rows"] == 0:
            print("No issues detected; alert not required.")
            return
        _send_teams_alert(validation_summary)

    @task
    def save_file(validation_summary: Dict[str, Any]):
        """
        Split and save the file based on validation results.
        
        Routes files to:
        - good-data/ if all rows valid
        - bad-data/ if all rows invalid
        - Splits into good_* and bad_* files if mixed
        """
        file_path = Path(validation_summary["file_path"])
        df = _load_dataframe(file_path)
        valid_indices = validation_summary["valid_indices"]
        invalid_indices = validation_summary["invalid_indices"]

        if validation_summary["invalid_rows"] == 0:
            destination = GOOD_DATA_FOLDER / file_path.name
            shutil.move(file_path, destination)
            print(f"File passed validation. Moved to good-data: {destination}")
            return

        archive_target = INGESTED_ARCHIVE_FOLDER / file_path.name
        shutil.move(file_path, archive_target)
        print(f"Archived original file to {archive_target}")

        invalid_df = df.loc[invalid_indices]
        if validation_summary["valid_rows"] == 0:
            bad_path = BAD_DATA_FOLDER / file_path.name
            _write_dataframe(invalid_df, bad_path)
            print(f"All rows invalid. Saved file to bad-data: {bad_path}")
            return

        valid_df = df.loc[valid_indices]
        extension = file_path.suffix.lower() or ".csv"
        good_path = GOOD_DATA_FOLDER / f"{file_path.stem}_good{extension}"
        bad_path = BAD_DATA_FOLDER / f"{file_path.stem}_bad{extension}"
        _write_dataframe(valid_df, good_path)
        _write_dataframe(invalid_df, bad_path)
        print(f"Split file saved. Good rows -> {good_path}, Bad rows -> {bad_path}")

    selected_file = read_data()
    validation_result = validate_data(selected_file)
    ingestion_run_id = save_statistics(validation_result)

    with TaskGroup(group_id="post_validation_tasks"):
        send_alerts(validation_result)
        save_file(validation_result)
        save_data_errors(validation_result, ingestion_run_id)


data_ingestion_dag()


