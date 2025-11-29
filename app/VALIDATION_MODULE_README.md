# 🎬 Great Expectations Validation Module

## Overview

The **validation module** (`app/validation.py`) provides comprehensive data quality validation for movie datasets using the Great Expectations framework. This modular design separates validation logic from the Airflow DAG, making it easy to test, maintain, and showcase.

---

## 📁 File Location

```
app/
├── validation.py          # Main validation module (NEW - 400+ lines)
├── VALIDATION_MODULE_README.md  # This documentation
└── ...
```

---

## 🎯 Key Features

### 1. **Modular Design**
- ✅ Separate validation logic from DAG orchestration
- ✅ Reusable functions for different data sources
- ✅ Easy to test independently
- ✅ Clear documentation with docstrings

### 2. **7 Validation Rules**
| Column | Rule | Severity | Expectation Type |
|--------|------|----------|------------------|
| `overview` | Must not be null or empty | **HIGH** | `expect_column_values_to_not_be_null` |
| `vote_average` | Must be between 0 and 10 | MEDIUM | `expect_column_values_to_be_between` |
| `vote_count` | Must be >= 0 | MEDIUM | `expect_column_values_to_be_between` |
| `runtime` | Must be positive | LOW | `expect_column_values_to_be_between` |
| `release_date` | Must exist and not be in future | **HIGH** | `expect_column_values_to_not_be_null` |
| `popularity` | Must be >= 0 | MEDIUM | `expect_column_values_to_be_between` |
| `genres` | Must not be null or empty | LOW | `expect_column_values_to_not_be_null` |

### 3. **HTML Validation Reports**
- Beautiful styled HTML reports with:
  - ✅ Expectation summary table
  - ✅ Pass/Fail status indicators
  - ✅ Percentage of unexpected values
  - ✅ Detected issues with severity levels
  - ✅ Timestamp tracking

### 4. **Criticality Classification**
Automatic severity assessment based on invalid row percentage:
- 🔴 **HIGH**: >= 50% of rows invalid (immediate action required)
- 🟠 **MEDIUM**: >= 10% and < 50% invalid (concerning)
- 🟢 **LOW**: < 10% invalid (acceptable)

---

## 🔧 Module Structure

### **Main Functions**

#### 1. `validate_dataframe(df: pd.DataFrame) -> Dict`
**Purpose**: Run all validation rules on a DataFrame

**Returns**:
```python
{
    "expectations": [...]     # List of Great Expectations results
    "issues": [...]           # Detected data quality issues
    "valid_indices": [...]    # Row indices that passed
    "invalid_indices": [...]  # Row indices that failed
}
```

**Example**:
```python
from app.validation import validate_dataframe
import pandas as pd

df = pd.read_csv("movies.csv")
result = validate_dataframe(df)

print(f"Valid rows: {len(result['valid_indices'])}")
print(f"Invalid rows: {len(result['invalid_indices'])}")
print(f"Issues detected: {len(result['issues'])}")
```

---

#### 2. `render_validation_report(file_name, validation_result, output_folder) -> Path`
**Purpose**: Generate HTML validation report

**Returns**: Path to generated HTML file

**Example**:
```python
from app.validation import validate_dataframe, render_validation_report
from pathlib import Path

df = pd.read_csv("movies.csv")
result = validate_dataframe(df)
report_path = render_validation_report(
    "movies.csv",
    result,
    Path("data/validation-reports")
)
print(f"Report saved to: {report_path}")
```

---

#### 3. `calculate_criticality(total_rows, invalid_rows) -> str`
**Purpose**: Determine criticality level

**Returns**: `"high"`, `"medium"`, or `"low"`

**Example**:
```python
from app.validation import calculate_criticality

criticality = calculate_criticality(total_rows=100, invalid_rows=60)
print(criticality)  # Output: "high"
```

---

#### 4. `run_validation_suite(df, file_name, output_folder) -> Dict`
**Purpose**: One-call convenience function - validates data AND generates report

**Returns**: Comprehensive validation summary with all metrics

**Example**:
```python
from app.validation import run_validation_suite
from pathlib import Path
import pandas as pd

df = pd.read_csv("movies.csv")
result = run_validation_suite(
    df=df,
    file_name="movies.csv",
    output_folder=Path("data/validation-reports")
)

print(f"Status: {result['status']}")           # "passed" or "failed"
print(f"Criticality: {result['criticality']}")  # "low", "medium", "high"
print(f"Total rows: {result['total_rows']}")
print(f"Valid rows: {result['valid_rows']}")
print(f"Invalid rows: {result['invalid_rows']}")
print(f"Report: {result['report_path']}")
```

---

### **Validation Functions** (Internal)

Each column has a dedicated validation function:
- `_validate_overview()`
- `_validate_vote_average()`
- `_validate_vote_count()`
- `_validate_runtime()`
- `_validate_release_date()`
- `_validate_popularity()`
- `_validate_genres()`

These functions return:
- `failure_mask`: Boolean Series indicating failed rows
- `expectation_result`: Great Expectations JSON result

---

## 🔗 Integration with Airflow DAG

### **Before Refactoring** (Old Way)
```python
# All validation logic embedded in DAG (200+ lines)
def _evaluate_rows(df):
    # Complex validation logic here...
    pass

def _render_report(...):
    # Report generation here...
    pass

@task
def validate_data(file_path):
    df = _load_dataframe(file_path)
    evaluation = _evaluate_rows(df)  # Embedded logic
    # ...
```

### **After Refactoring** (New Way)
```python
from app.validation import run_validation_suite

@task
def validate_data(file_path: str) -> Dict[str, Any]:
    """
    Validate data using Great Expectations validation module.
    
    This task uses app/validation.py to run all validation rules
    and generate a comprehensive validation report.
    """
    ctx = get_current_context()
    df = _load_dataframe(Path(file_path))
    
    # Run validation suite from app/validation.py (1 line!)
    validation_result = run_validation_suite(
        df=df,
        file_name=Path(file_path).name,
        output_folder=VALIDATION_REPORTS_FOLDER,
    )
    
    # Add DAG context
    validation_result["file_path"] = file_path
    validation_result["report_url"] = _report_link(Path(validation_result["report_path"]))
    validation_result["dag_run_id"] = ctx["dag_run"].run_id
    validation_result["task_id"] = ctx["task_instance"].task_id
    
    return validation_result
```

**Benefits**:
- ✅ DAG code reduced from ~200 lines to ~20 lines
- ✅ Validation logic can be tested independently
- ✅ Reusable across multiple DAGs or scripts
- ✅ Easy to showcase validation logic separately

---

## 📊 Sample Validation Report

### Example HTML Output

```html
🎬 Validation Report - raw_movies_0042.csv

📊 Expectation Summary
┌────┬────────────────────────────────────────────┬────────┬───────────────┐
│ #  │ Expectation                                │ Status │ Unexpected %  │
├────┼────────────────────────────────────────────┼────────┼───────────────┤
│ 1  │ expect_column_values_to_not_be_null        │   ✅   │     0.00%     │
│ 2  │ expect_column_values_to_be_between         │   ❌   │    15.50%     │
│ 3  │ expect_column_values_to_be_between         │   ✅   │     0.00%     │
│ 4  │ expect_column_values_to_be_between         │   ❌   │     8.20%     │
│ 5  │ expect_column_values_to_not_be_null        │   ❌   │    12.30%     │
│ 6  │ expect_column_values_to_be_between         │   ✅   │     0.00%     │
│ 7  │ expect_column_values_to_not_be_null        │   ❌   │     6.80%     │
└────┴────────────────────────────────────────────┴────────┴───────────────┘

🔍 Detected Issues
• HIGH: Overview must be present - 12 rows (12.30%)
• MEDIUM: Vote average must be between 0 and 10 - 15 rows (15.50%)
• LOW: Runtime must be positive - 8 rows (8.20%)
• LOW: Genre must be provided - 6 rows (6.80%)

Report generated at 20251129T145230Z UTC
```

---

## 🧪 Testing the Validation Module

### **Standalone Testing** (Without Airflow)

```python
# test_validation.py
from app.validation import run_validation_suite
from pathlib import Path
import pandas as pd

# Create test DataFrame
data = {
    'overview': ['Great movie', None, 'Another movie'],
    'vote_average': [8.5, 11.0, 7.2],  # 11.0 will fail
    'vote_count': [100, 200, -5],      # -5 will fail
    'runtime': [120, 95, 0],           # 0 will fail
    'release_date': ['2023-01-01', '2030-01-01', '2022-06-15'],  # 2030 will fail
    'popularity': [50.5, 30.2, 20.1],
    'genres': ['Action', 'Drama', '']  # Empty will fail
}
df = pd.DataFrame(data)

# Run validation
result = run_validation_suite(
    df=df,
    file_name="test_data.csv",
    output_folder=Path("test_reports")
)

# Check results
print(f"✅ Total rows: {result['total_rows']}")
print(f"✅ Valid rows: {result['valid_rows']}")
print(f"❌ Invalid rows: {result['invalid_rows']}")
print(f"📊 Status: {result['status']}")
print(f"🎯 Criticality: {result['criticality']}")
print(f"📁 Report: {result['report_path']}")

# Show detected issues
for issue in result['issues']:
    print(f"  • {issue['severity'].upper()}: {issue['description']} "
          f"({issue['affected_rows']} rows, {issue['percentage']}%)")
```

---

## 🎓 For Demonstration/Defense

### **Show Case Points**

1. **Modular Architecture**
   - "We separated validation logic into `app/validation.py` for better maintainability"
   - "This allows us to test validation independently from Airflow"

2. **Code Quality**
   - "Each validation rule has its own function with clear docstrings"
   - "We use Great Expectations industry-standard framework"
   - "Configuration-driven approach with `VALIDATION_RULES` dictionary"

3. **Comprehensive Testing**
   - "We can run validation standalone without Airflow"
   - "7 validation rules covering all critical movie data fields"
   - "Automatic criticality classification (HIGH/MEDIUM/LOW)"

4. **Production Ready**
   - "HTML reports for business users"
   - "Row-level tracking for data splitting"
   - "Severity-based alerting integration"

5. **Easy to Extend**
   - "Adding new validation rules is simple - just add to `VALIDATION_RULES`"
   - "Can reuse same module for different datasets"
   - "Clean separation of concerns"

---

## 📝 Configuration

All validation rules are defined in `VALIDATION_RULES` dictionary:

```python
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
    # ... more rules
}
```

**To add a new rule**:
1. Add entry to `VALIDATION_RULES`
2. Create `_validate_<column_name>()` function
3. Add function to `validators` dictionary in `validate_dataframe()`

---

## 🚀 Benefits of This Approach

| Aspect | Before | After |
|--------|--------|-------|
| **Code Organization** | 200+ lines in DAG | 20 lines in DAG, 400+ in module |
| **Testability** | Hard to test (needs Airflow) | Easy standalone testing |
| **Reusability** | DAG-specific | Reusable across projects |
| **Maintainability** | Complex embedded logic | Clean separation of concerns |
| **Documentation** | Limited comments | Comprehensive docstrings |
| **Showcase** | Hard to explain | Clear module to demonstrate |

---

## 🔍 Related Files

- **`app/validation.py`** - Main validation module (THIS FILE)
- **`dags/data_ingestion_dag.py`** - Airflow DAG using validation module
- **`data/validation-reports/`** - Generated HTML reports
- **`monitoring/grafana/dashboards/data_operations_dashboard.json`** - Grafana dashboard tracking validation metrics

---

## 📚 Great Expectations Documentation

- **Official Docs**: https://docs.greatexpectations.io/
- **Expectations Gallery**: https://greatexpectations.io/expectations/
- **PandasDataset API**: https://legacy.docs.greatexpectations.io/en/latest/autoapi/great_expectations/dataset/pandas_dataset/index.html

---

## 🎯 Quick Start Guide

### **1. Run Validation on a File**
```python
from app.validation import run_validation_suite
from pathlib import Path
import pandas as pd

df = pd.read_csv("your_file.csv")
result = run_validation_suite(df, "your_file.csv", Path("reports"))
print(result)
```

### **2. Use in Airflow DAG**
```python
from app.validation import run_validation_suite

@task
def validate(file_path):
    df = pd.read_csv(file_path)
    return run_validation_suite(df, Path(file_path).name, REPORT_FOLDER)
```

### **3. View Generated Report**
```bash
# Start report server
cd data/validation-reports
python -m http.server 8888

# Open in browser
http://localhost:8888/
```

---

## ✅ Checklist for Defense

- [ ] Explain modular architecture (`app/validation.py` separate from DAG)
- [ ] Show 7 validation rules in `VALIDATION_RULES` configuration
- [ ] Demonstrate `run_validation_suite()` function with sample data
- [ ] Open HTML validation report in browser
- [ ] Explain criticality calculation (HIGH/MEDIUM/LOW)
- [ ] Show how DAG imports and uses validation module (1 function call)
- [ ] Mention Great Expectations industry-standard framework
- [ ] Highlight row-level tracking for data splitting
- [ ] Show Grafana dashboard displaying validation metrics
- [ ] Explain benefits: testability, reusability, maintainability

---

**Created**: November 29, 2025  
**Version**: 1.0  
**Author**: Data Engineering Team
