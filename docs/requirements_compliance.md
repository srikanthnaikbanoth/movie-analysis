# Project Requirements Compliance Check

**Date:** November 22, 2025  
**Project:** Movie Popularity Predictor - Data Science in Production

## ✅ Component Checklist

### 1. User Interface (Streamlit) ✅
- **Status:** COMPLIANT
- **Location:** `app/streamlit_app.py`
- **Features Implemented:**
  - ✅ **Prediction Page** with:
    - Form for single sample prediction (overview, vote_average, vote_count)
    - Upload button for CSV file batch predictions
    - Predict button calling FastAPI model service
    - Results displayed as dataframe with features + predictions
    - Data sent directly (not via file path) ✓
  - ✅ **Past Predictions Page** with:
    - Date selection (start and end date)
    - Source filter dropdown (webapp, scheduled predictions, all)
    - Query results from database via API

### 2. Model Service API (FastAPI) ✅
- **Status:** COMPLIANT
- **Location:** `app/api.py`
- **Endpoints Implemented:**
  - ✅ `/predict` - Single and multi prediction (no file input, called once for batch)
  - ✅ `/past-predictions` - Query prediction history with filters
- **Database Integration:**
  - ✅ Saves predictions with features to PostgreSQL
  - ✅ Reads past predictions for webapp queries

### 3. Database (PostgreSQL + SQLAlchemy) ✅
- **Status:** COMPLIANT
- **Location:** `app/models.py`, `app/db.py`
- **Tables:**
  - ✅ `prediction_history` - Stores predictions + features
  - ✅ `monitoring.ingestion_runs` - Ingestion statistics
  - ✅ `monitoring.data_quality_issues` - Data quality problems
  - ✅ `monitoring.prediction_runs` - Prediction job runs
- **Access Pattern:**
  - ✅ API: write predictions, read history
  - ✅ Ingestion DAG: write quality issues
  - ✅ Grafana: read for dashboards

### 4. Data Ingestion Job (Airflow) ✅
- **Status:** COMPLIANT
- **Location:** `dags/data_ingestion_dag.py`
- **Schedule:** Every 1 minute ✓
- **Tasks (matching requirements):**
  1. ✅ `read_data` - Reads one file randomly from raw-data folder
  2. ✅ `validate_data` - Validates quality using Great Expectations
  3. ✅ `save_statistics` - Saves ingestion stats to database
  4. ✅ `send_alerts` - Generates HTML report + Teams notification
  5. ✅ `save_file` - Splits and saves to good-data/bad-data folders

- **Parallel Execution:** ✅
  - `send_alerts`, `save_file`, and `save_data_errors` run in parallel via TaskGroup

- **Data Validation:**
  - ✅ Great Expectations for quality checks
  - ✅ HTML reports generated in `data/validation-reports/`
  - ✅ Criticality levels (high, medium, low)
  - ✅ Teams webhook alerts with clickable report links

- **File Management:**
  - ✅ No errors → `good-data/`
  - ✅ All errors → `bad-data/`
  - ✅ Partial errors → split into `good-data/` + `bad-data/`

### 5. Prediction Job (Airflow) ✅
- **Status:** COMPLIANT
- **Location:** `dags/prediction_dag.py`
- **Schedule:** Every 2 minutes ✓
- **Tasks:**
  1. ✅ `check_for_new_data` - Checks for new files in good-data
     - Returns file list or skips DAG run (not just task)
     - Uses manifest tracking (no file deletion/move required)
  2. ✅ `make_predictions` - Makes API calls for predictions
     - Reads files from `check_for_new_data` output
     - Calls `/predict` endpoint

### 6. Monitoring Dashboards (Grafana) ⚠️
- **Status:** PARTIALLY COMPLIANT
- **Location:** `monitoring/grafana/`
- **Requirements:**
  - 📋 **2 Dashboards Required:**
    1. **Ingested Data Monitoring** (for data operations)
    2. **Data Drift + Prediction Issues** (for ML engineers)
  
- **Current Status:**
  - ✅ Grafana provisioning configured
  - ✅ PostgreSQL data source configured
  - ✅ Real-time data available in database
  - ⚠️ **ACTION NEEDED:** Create 2 dashboard JSON files with:
    - 4 graphs each (8 total)
    - Temporal statistics (last 10 min, 30 min, etc.)
    - Thresholds with colors (green/orange/red)
    - Grafana alerts for critical issues

## 📝 Supporting Scripts

### Data Preparation ✅
- **Status:** COMPLIANT
- **Location:** `scripts/generate_ingestion_data.py`
- **Features:**
  - ✅ Splits dataset into multiple files
  - ✅ Takes number of files (not rows per file) as parameter
  - ✅ Outputs to `data/raw-data/` folder

### Error Generation Notebook ⚠️
- **Status:** ACTION NEEDED
- **Requirements:**
  - Generate 7+ error types in raw data
  - Demo-ready notebook for follow-up session
- **Suggested Error Types:**
  1. Missing required column
  2. NULL values in required field
  3. Invalid value range (negative age)
  4. Unknown categorical values
  5. Type mismatch (string in numeric column)
  6. Future dates where not allowed
  7. Duplicate records

## 🎯 Action Items

### High Priority
1. ⚠️ **Create Grafana Dashboards** (2 dashboards, 4 graphs each)
   - Dashboard 1: Ingestion Data Quality Monitoring
   - Dashboard 2: Model Drift & Prediction Issues

2. ⚠️ **Create Error Generation Notebook**
   - Generate 7+ data quality error types
   - Document error scenarios
   - Prepare for demo

### Medium Priority
3. 📋 Update `README.md` with:
   - Architecture diagram reference
   - Setup instructions
   - Task naming aligned with requirements

## ✅ Verified Functionality

### Recent Test Results (Nov 22, 18:05)
- ✅ Ingestion DAG: 3 consecutive successful runs
- ✅ Task renaming applied:
  - `pick_raw_file` → `read_data`
  - `split_and_save_data` → `save_file`
- ✅ Database tables created and operational
- ✅ Monitoring schema active
- ✅ Task parallelization working (TaskGroup)

### Raw Data Status
- ✅ 10 CSV files in `data/raw-data/`
- ✅ Files being processed successfully
- ✅ Good/bad data split working
- ✅ Validation reports generated

## 📊 Compliance Summary

| Component | Status | Compliance % |
|-----------|--------|--------------|
| Streamlit UI | ✅ Complete | 100% |
| FastAPI Service | ✅ Complete | 100% |
| PostgreSQL DB | ✅ Complete | 100% |
| Ingestion DAG | ✅ Complete | 100% |
| Prediction DAG | ✅ Complete | 100% |
| Grafana Setup | ⚠️ Partial | 50% |
| Scripts | ✅ Complete | 100% |
| Error Notebook | ⚠️ Pending | 0% |
| **Overall** | **⚠️** | **87.5%** |

## 🔧 Technical Details

### Task Naming Compliance
✅ All task names now match requirements exactly:
- `read_data` (was pick_raw_file)
- `validate_data` ✓
- `save_statistics` ✓
- `send_alerts` ✓
- `save_file` (was split_and_save_data)
- `save_data_errors` ✓
- `check_for_new_data` ✓
- `make_predictions` ✓

### Environment Variables
- `PREDICTIONS_PORT=5432` (internal Docker network)
- `PREDICTIONS_HOST=postgres_db`
- `PREDICTIONS_DB=predictions`
- `TEAMS_WEBHOOK_URL` (optional for alerts)
- `VALIDATION_REPORT_BASE_URL` (for clickable links)

---

**Next Steps:** Focus on Grafana dashboard creation and error generation notebook to achieve 100% compliance.
