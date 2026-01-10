from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
from great_expectations.dataset import PandasDataset
VALIDATION_RULES = {
    "overview": {
        "description": "Overview must be present",
        "severity": "high",
        "expectation": "expect_column_values_to_not_be_null",
    },
    "vote_average": {
        "description": "Vote average must be between 0 and 10",
        "severity": "medium",
        "expectation": "expect_column_values_to_be_between",
        "min_value": 0,
        "max_value": 10,
    },
    "vote_count": {
        "description": "Vote count must be >= 0",
        "severity": "medium",
        "expectation": "expect_column_values_to_be_between",
        "min_value": 0,
        "max_value": None,
    },
    "runtime": {
        "description": "Runtime must be positive",
        "severity": "low",
        "expectation": "expect_column_values_to_be_between",
        "min_value": 0,
        "max_value": None,
    },
    "release_date": {
        "description": "Release date must exist and not be in the future",
        "severity": "high",
        "expectation": "expect_column_values_to_not_be_null",
    },
    "popularity": {
        "description": "Popularity must be >= 0",
        "severity": "medium",
        "expectation": "expect_column_values_to_be_between",
        "min_value": 0,
        "max_value": None,
    },
    "genres": {
        "description": "Genre must be provided",
        "severity": "low",
        "expectation": "expect_column_values_to_not_be_null",
    },
}


def _boolean_mask(series: pd.Series) -> pd.Series:
    return series.fillna(False)


def _validate_overview(df: pd.DataFrame, ge_df: PandasDataset) -> tuple:
    if "overview" not in df.columns:
        return pd.Series(False, index=df.index), None
    
    mask = df["overview"].isna() | df["overview"].astype(str).str.strip().eq("")
    result = ge_df.expect_column_values_to_not_be_null(
        "overview", result_format="SUMMARY"
    ).to_json_dict()
    
    return _boolean_mask(mask), result


def _validate_vote_average(df: pd.DataFrame, ge_df: PandasDataset) -> tuple:
    if "vote_average" not in df.columns:
        return pd.Series(False, index=df.index), None
    
    mask = ~df["vote_average"].between(0, 10, inclusive="both")
    result = ge_df.expect_column_values_to_be_between(
        "vote_average", min_value=0, max_value=10, result_format="SUMMARY"
    ).to_json_dict()
    
    return _boolean_mask(mask), result


def _validate_vote_count(df: pd.DataFrame, ge_df: PandasDataset) -> tuple:
    if "vote_count" not in df.columns:
        return pd.Series(False, index=df.index), None
    
    mask = df["vote_count"].fillna(-1) < 0
    result = ge_df.expect_column_values_to_be_between(
        "vote_count", min_value=0, max_value=None, result_format="SUMMARY"
    ).to_json_dict()
    
    return _boolean_mask(mask), result


def _validate_runtime(df: pd.DataFrame, ge_df: PandasDataset) -> tuple:
    if "runtime" not in df.columns:
        return pd.Series(False, index=df.index), None
    
    mask = df["runtime"].fillna(0) <= 0
    result = ge_df.expect_column_values_to_be_between(
        "runtime", min_value=0, max_value=None, result_format="SUMMARY"
    ).to_json_dict()
    
    return _boolean_mask(mask), result


def _validate_release_date(df: pd.DataFrame, ge_df: PandasDataset) -> tuple:
    if "release_date" not in df.columns:
        return pd.Series(False, index=df.index), None
    
    now_utc = pd.Timestamp.utcnow().tz_localize(None)
    parsed = pd.to_datetime(df["release_date"], errors="coerce")
    mask = parsed.isna() | (parsed > now_utc)
    result = ge_df.expect_column_values_to_not_be_null(
        "release_date", result_format="SUMMARY"
    ).to_json_dict()
    
    return _boolean_mask(mask), result


def _validate_popularity(df: pd.DataFrame, ge_df: PandasDataset) -> tuple:
    if "popularity" not in df.columns:
        return pd.Series(False, index=df.index), None
    
    mask = df["popularity"].fillna(-1) < 0
    result = ge_df.expect_column_values_to_be_between(
        "popularity", min_value=0, max_value=None, result_format="SUMMARY"
    ).to_json_dict()
    
    return _boolean_mask(mask), result


def _validate_genres(df: pd.DataFrame, ge_df: PandasDataset) -> tuple:
    if "genres" not in df.columns:
        return pd.Series(False, index=df.index), None
    
    mask = df["genres"].isna() | df["genres"].astype(str).str.strip().eq("")
    result = ge_df.expect_column_values_to_not_be_null(
        "genres", result_format="SUMMARY"
    ).to_json_dict()
    
    return _boolean_mask(mask), result



def validate_dataframe(df: pd.DataFrame) -> Dict[str, Any]:
    ge_df = PandasDataset(df.copy())
    expectation_results: List[Dict[str, Any]] = []
    invalid_mask = pd.Series(False, index=df.index)
    issues: List[Dict[str, Any]] = []
    validators = {
        "overview": _validate_overview,
        "vote_average": _validate_vote_average,
        "vote_count": _validate_vote_count,
        "runtime": _validate_runtime,
        "release_date": _validate_release_date,
        "popularity": _validate_popularity,
        "genres": _validate_genres,
    }
    
    for column_name, validator_func in validators.items():
        failure_mask, expectation_result = validator_func(df, ge_df)
        
        if expectation_result is not None:
            expectation_results.append(expectation_result)
        
        count = int(failure_mask.sum())
        if count > 0:
            invalid_mask = invalid_mask | failure_mask
            rule = VALIDATION_RULES[column_name]
            percentage = round((count / len(df)) * 100, 2) if len(df) else 0
            issues.append({
                "issue_type": column_name,
                "description": rule["description"],
                "severity": rule["severity"],
                "affected_rows": count,
                "percentage": percentage,
            })
    
    valid_indices = df.index[~invalid_mask].tolist()
    invalid_indices = df.index[invalid_mask].tolist()
    
    return {
        "expectations": expectation_results,
        "issues": issues,
        "valid_indices": valid_indices,
        "invalid_indices": invalid_indices,
    }


def render_validation_report(
    file_name: str,
    validation_result: Dict[str, Any],
    output_folder: Path,
) -> Path:
    output_folder.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    out_path = output_folder / f"validation_{Path(file_name).stem}_{timestamp}.html"
    
    expectation_results = validation_result["expectations"]
    issues = validation_result["issues"]
    report_rows = []
    for idx, res in enumerate(expectation_results):
        try:
            if res and res.get('expectation_config'):
                exp_type = str(res.get('expectation_config', {}).get('expectation_type', 'N/A'))
                success = 'PASS' if res.get('success', False) else 'FAIL'
                unexpected_pct = (res.get('result') or {}).get('unexpected_percent', 0)
                report_rows.append(
                    f"<tr><td>{idx + 1}</td><td>{exp_type}</td>"
                    f"<td>{success}</td><td>{unexpected_pct:.2f}%</td></tr>"
                )
        except Exception as e:
            print(f"Skipping result {idx} due to error: {e}")
            continue
    
    rows = "".join(report_rows)
    issue_rows = "".join(
        f"<li><strong>{issue['severity'].upper()}</strong>: {issue['description']} "
        f"- {issue['affected_rows']} rows ({issue['percentage']}%)</li>"
        for issue in issues
    ) or "<li>No issues detected.</li>"
    html = f"""
    <html>
        <head>
            <meta charset='utf-8' />
            <title>Validation Report - {file_name}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 2rem; background-color: #f9f9f9; }}
                h1 {{ color: #333; border-bottom: 3px solid #007acc; padding-bottom: 0.5rem; }}
                h2 {{ color: #555; margin-top: 2rem; }}
                table {{ border-collapse: collapse; width: 100%; background: white; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
                th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
                th {{ background-color: #007acc; color: white; font-weight: bold; }}
                tr:hover {{ background-color: #f5f5f5; }}
                ul {{ background: white; padding: 1.5rem; border-radius: 4px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
                li {{ margin: 0.5rem 0; }}
                strong {{ color: #d9534f; }}
            </style>
        </head>
        <body>
            <h1>Validation Report - {file_name}</h1>
            <h2>Expectation Summary</h2>
            <table>
                <tr><th>#</th><th>Expectation</th><th>Status</th><th>Unexpected %</th></tr>
                {rows}
            </table>
            <h2>Detected Issues</h2>
            <ul>{issue_rows}</ul>
            <p style="color: #777; margin-top: 2rem; font-size: 0.9em;">
                Report generated at {timestamp} UTC
            </p>
        </body>
    </html>
    """
    
    out_path.write_text(html, encoding="utf-8")
    return out_path


def calculate_criticality(total_rows: int, invalid_rows: int) -> str:
    if total_rows == 0 or invalid_rows == 0:
        return "low"
    
    ratio = invalid_rows / total_rows
    
    if ratio >= 0.5:
        return "high"
    if ratio >= 0.1:
        return "medium"
    return "low"



def run_validation_suite(
    df: pd.DataFrame,
    file_name: str,
    output_folder: Path,
) -> Dict[str, Any]:
    validation_result = validate_dataframe(df)
    
    try:
        report_path = render_validation_report(file_name, validation_result, output_folder)
        report_path_str = str(report_path)
    except Exception as e:
        print(f"Warning: Failed to generate validation report: {e}")
        report_path_str = None
    
    total_rows = len(df)
    valid_rows = len(validation_result["valid_indices"])
    invalid_rows = len(validation_result["invalid_indices"])
    status = "passed" if invalid_rows == 0 else "failed"
    criticality = calculate_criticality(total_rows, invalid_rows)
    
    return {
        **validation_result,
        "report_path": report_path_str,
        "total_rows": total_rows,
        "valid_rows": valid_rows,
        "invalid_rows": invalid_rows,
        "status": status,
        "criticality": criticality,
        "file_name": file_name,
    }
