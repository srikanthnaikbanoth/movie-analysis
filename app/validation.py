"""
Great Expectations Validation Module

This module provides data validation functionality using Great Expectations framework.
It validates movie data against predefined quality rules and generates validation reports.

Key Features:
- Column-level validation (overview, vote_average, vote_count, runtime, release_date, popularity, genres)
- Severity-based issue classification (high, medium, low)
- HTML validation reports with detailed expectation results
- Row-level validation tracking (valid vs invalid indices)

Usage:
    from app.validation import validate_dataframe, render_validation_report
    
    df = pd.read_csv("movie_data.csv")
    validation_result = validate_dataframe(df)
    report_path = render_validation_report("movie_data.csv", validation_result)
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
from great_expectations.dataset import PandasDataset


# ═══════════════════════════════════════════════════════════════════════════
# VALIDATION CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════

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


# ═══════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════

def _boolean_mask(series: pd.Series) -> pd.Series:
    """Convert series to boolean mask, treating NaN as False."""
    return series.fillna(False)


def _validate_overview(df: pd.DataFrame, ge_df: PandasDataset) -> tuple:
    """Validate overview column - must not be null or empty."""
    if "overview" not in df.columns:
        return pd.Series(False, index=df.index), None
    
    mask = df["overview"].isna() | df["overview"].astype(str).str.strip().eq("")
    result = ge_df.expect_column_values_to_not_be_null(
        "overview", result_format="SUMMARY"
    ).to_json_dict()
    
    return _boolean_mask(mask), result


def _validate_vote_average(df: pd.DataFrame, ge_df: PandasDataset) -> tuple:
    """Validate vote_average column - must be between 0 and 10."""
    if "vote_average" not in df.columns:
        return pd.Series(False, index=df.index), None
    
    mask = ~df["vote_average"].between(0, 10, inclusive="both")
    result = ge_df.expect_column_values_to_be_between(
        "vote_average", min_value=0, max_value=10, result_format="SUMMARY"
    ).to_json_dict()
    
    return _boolean_mask(mask), result


def _validate_vote_count(df: pd.DataFrame, ge_df: PandasDataset) -> tuple:
    """Validate vote_count column - must be >= 0."""
    if "vote_count" not in df.columns:
        return pd.Series(False, index=df.index), None
    
    mask = df["vote_count"].fillna(-1) < 0
    result = ge_df.expect_column_values_to_be_between(
        "vote_count", min_value=0, max_value=None, result_format="SUMMARY"
    ).to_json_dict()
    
    return _boolean_mask(mask), result


def _validate_runtime(df: pd.DataFrame, ge_df: PandasDataset) -> tuple:
    """Validate runtime column - must be positive."""
    if "runtime" not in df.columns:
        return pd.Series(False, index=df.index), None
    
    mask = df["runtime"].fillna(0) <= 0
    result = ge_df.expect_column_values_to_be_between(
        "runtime", min_value=0, max_value=None, result_format="SUMMARY"
    ).to_json_dict()
    
    return _boolean_mask(mask), result


def _validate_release_date(df: pd.DataFrame, ge_df: PandasDataset) -> tuple:
    """Validate release_date column - must exist and not be in the future."""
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
    """Validate popularity column - must be >= 0."""
    if "popularity" not in df.columns:
        return pd.Series(False, index=df.index), None
    
    mask = df["popularity"].fillna(-1) < 0
    result = ge_df.expect_column_values_to_be_between(
        "popularity", min_value=0, max_value=None, result_format="SUMMARY"
    ).to_json_dict()
    
    return _boolean_mask(mask), result


def _validate_genres(df: pd.DataFrame, ge_df: PandasDataset) -> tuple:
    """Validate genres column - must not be null or empty."""
    if "genres" not in df.columns:
        return pd.Series(False, index=df.index), None
    
    mask = df["genres"].isna() | df["genres"].astype(str).str.strip().eq("")
    result = ge_df.expect_column_values_to_not_be_null(
        "genres", result_format="SUMMARY"
    ).to_json_dict()
    
    return _boolean_mask(mask), result


# ═══════════════════════════════════════════════════════════════════════════
# MAIN VALIDATION FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════

def validate_dataframe(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Validate a movie dataframe against all Great Expectations rules.
    
    This function runs validation checks on all configured columns and returns
    comprehensive validation results including:
    - List of all expectation results
    - Detected data quality issues with severity levels
    - Valid and invalid row indices for data splitting
    
    Args:
        df: Pandas DataFrame containing movie data
        
    Returns:
        Dictionary containing:
            - expectations: List of Great Expectations results
            - issues: List of detected data quality issues
            - valid_indices: List of row indices that passed all validations
            - invalid_indices: List of row indices that failed any validation
            
    Example:
        >>> df = pd.read_csv("movies.csv")
        >>> result = validate_dataframe(df)
        >>> print(f"Valid rows: {len(result['valid_indices'])}")
        >>> print(f"Invalid rows: {len(result['invalid_indices'])}")
        >>> print(f"Issues detected: {len(result['issues'])}")
    """
    ge_df = PandasDataset(df.copy())
    expectation_results: List[Dict[str, Any]] = []
    invalid_mask = pd.Series(False, index=df.index)
    issues: List[Dict[str, Any]] = []
    
    # Define validation functions mapping
    validators = {
        "overview": _validate_overview,
        "vote_average": _validate_vote_average,
        "vote_count": _validate_vote_count,
        "runtime": _validate_runtime,
        "release_date": _validate_release_date,
        "popularity": _validate_popularity,
        "genres": _validate_genres,
    }
    
    # Run all validations
    for column_name, validator_func in validators.items():
        failure_mask, expectation_result = validator_func(df, ge_df)
        
        if expectation_result is not None:
            expectation_results.append(expectation_result)
        
        # Register issue if failures detected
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
    
    # Determine valid and invalid row indices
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
    """
    Generate HTML validation report from validation results.
    
    Creates a comprehensive HTML report showing:
    - Summary of all expectation checks (passed/failed)
    - Detected data quality issues with severity levels
    - Percentage of unexpected values for each check
    
    Args:
        file_name: Name of the file being validated
        validation_result: Dictionary returned by validate_dataframe()
        output_folder: Directory where report HTML will be saved
        
    Returns:
        Path object pointing to the generated HTML report
        
    Example:
        >>> result = validate_dataframe(df)
        >>> report_path = render_validation_report(
        ...     "movies.csv",
        ...     result,
        ...     Path("data/validation-reports")
        ... )
        >>> print(f"Report saved to: {report_path}")
    """
    output_folder.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    out_path = output_folder / f"validation_{Path(file_name).stem}_{timestamp}.html"
    
    expectation_results = validation_result["expectations"]
    issues = validation_result["issues"]
    
    # Build expectation summary table rows
    report_rows = []
    for idx, res in enumerate(expectation_results):
        try:
            if res and res.get('expectation_config'):
                exp_type = str(res.get('expectation_config', {}).get('expectation_type', 'N/A'))
                success = '✅' if res.get('success', False) else '❌'
                unexpected_pct = (res.get('result') or {}).get('unexpected_percent', 0)
                report_rows.append(
                    f"<tr><td>{idx + 1}</td><td>{exp_type}</td>"
                    f"<td>{success}</td><td>{unexpected_pct:.2f}%</td></tr>"
                )
        except Exception as e:
            print(f"Skipping result {idx} due to error: {e}")
            continue
    
    rows = "".join(report_rows)
    
    # Build issues list
    issue_rows = "".join(
        f"<li><strong>{issue['severity'].upper()}</strong>: {issue['description']} "
        f"- {issue['affected_rows']} rows ({issue['percentage']}%)</li>"
        for issue in issues
    ) or "<li>No issues detected.</li>"
    
    # Generate HTML report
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
            <h1>🎬 Validation Report - {file_name}</h1>
            <h2>📊 Expectation Summary</h2>
            <table>
                <tr><th>#</th><th>Expectation</th><th>Status</th><th>Unexpected %</th></tr>
                {rows}
            </table>
            <h2>🔍 Detected Issues</h2>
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
    """
    Calculate criticality level based on invalid row percentage.
    
    Criticality Levels:
    - HIGH: >= 50% of rows are invalid (immediate attention required)
    - MEDIUM: >= 10% and < 50% of rows are invalid (concerning)
    - LOW: < 10% of rows are invalid (acceptable)
    
    Args:
        total_rows: Total number of rows in dataset
        invalid_rows: Number of rows that failed validation
        
    Returns:
        String indicating criticality level: "high", "medium", or "low"
        
    Example:
        >>> calculate_criticality(100, 60)  # 60% invalid
        'high'
        >>> calculate_criticality(100, 25)  # 25% invalid
        'medium'
        >>> calculate_criticality(100, 5)   # 5% invalid
        'low'
    """
    if total_rows == 0 or invalid_rows == 0:
        return "low"
    
    ratio = invalid_rows / total_rows
    
    if ratio >= 0.5:
        return "high"
    if ratio >= 0.1:
        return "medium"
    return "low"


# ═══════════════════════════════════════════════════════════════════════════
# VALIDATION SUITE - CONVENIENCE FUNCTION
# ═══════════════════════════════════════════════════════════════════════════

def run_validation_suite(
    df: pd.DataFrame,
    file_name: str,
    output_folder: Path,
) -> Dict[str, Any]:
    """
    Run complete validation suite and generate report in one call.
    
    This is a convenience function that combines validate_dataframe() and
    render_validation_report() into a single call. It validates the data,
    generates the HTML report, and returns a comprehensive summary.
    
    Args:
        df: Pandas DataFrame to validate
        file_name: Name of the file being validated (for report naming)
        output_folder: Directory where validation report will be saved
        
    Returns:
        Dictionary containing:
            - All fields from validate_dataframe()
            - report_path: Path to generated HTML report
            - total_rows: Total number of rows in dataset
            - valid_rows: Number of rows that passed validation
            - invalid_rows: Number of rows that failed validation
            - status: "passed" or "failed"
            - criticality: "low", "medium", or "high"
            
    Example:
        >>> df = pd.read_csv("movies.csv")
        >>> result = run_validation_suite(
        ...     df,
        ...     "movies.csv",
        ...     Path("data/validation-reports")
        ... )
        >>> print(f"Status: {result['status']}")
        >>> print(f"Criticality: {result['criticality']}")
        >>> print(f"Report: {result['report_path']}")
    """
    # Run validation
    validation_result = validate_dataframe(df)
    
    # Generate report with error handling
    try:
        report_path = render_validation_report(file_name, validation_result, output_folder)
        report_path_str = str(report_path)
    except Exception as e:
        print(f"Warning: Failed to generate validation report: {e}")
        report_path_str = None
    
    # Calculate summary statistics
    total_rows = len(df)
    valid_rows = len(validation_result["valid_indices"])
    invalid_rows = len(validation_result["invalid_indices"])
    status = "passed" if invalid_rows == 0 else "failed"
    criticality = calculate_criticality(total_rows, invalid_rows)
    
    # Combine results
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
