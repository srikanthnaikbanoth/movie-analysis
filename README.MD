# Movie Popularity Prediction - Data Science in Production

This project demonstrates a complete ML-powered application built for the "Data Science in Production" course, implementing end-to-end MLOps practices with automated data ingestion, validation, prediction pipelines, and real-time monitoring.

## 🚀 Quick Start

### Prerequisites
- Docker Desktop running
- Python 3.11+
- At least 8GB RAM

### Start All Services
```powershell
docker compose up -d
```

### Access Applications
- **Streamlit UI**: http://localhost:8501 (Make predictions, view history)
- **FastAPI Docs**: http://localhost:8000/docs (API endpoints)
- **Airflow UI**: http://localhost:8080 (admin/admin) (DAG monitoring)
- **Grafana**: http://localhost:3000 (admin/admin) (Real-time dashboards)

## 📊 Architecture

```
┌─────────────────┐
│  Streamlit UI   │──────┐
└─────────────────┘      │
                         ▼
┌─────────────────┐  ┌──────────┐  ┌────────────────┐
│ Airflow DAGs    │──▶│ FastAPI  │──▶│  PostgreSQL    │
│ (Ingestion &    │  └──────────┘  │  (Predictions  │
│  Prediction)    │                 │   & Monitoring)│
└─────────────────┘                 └────────────────┘
         │                                    ▲
         ▼                                    │
┌─────────────────┐                  ┌───────────────┐
│ Great           │                  │   Grafana     │
│ Expectations    │──────────────────▶│  Dashboards   │
│ (Validation)    │                  └───────────────┘
└─────────────────┘
```

## 🎯 Project Components

### 1. Data Ingestion Pipeline (Airflow DAG)
- **Schedule**: Every 1 minute
- **Tasks**: `read_data` → `validate_data` → `save_statistics` → (`send_alerts` || `save_file` || `save_data_errors`)
- **Validation**: Great Expectations with 7 validation rules
- **Output**: HTML reports, good-data/bad-data routing, Teams alerts

### 2. Prediction Pipeline (Airflow DAG)
- **Schedule**: Every 2 minutes
- **Tasks**: `check_for_new_data` → `make_predictions`
- **Features**: Manifest tracking (no file removal), automatic DAG skipping

### 3. FastAPI Model Service
- **Endpoints**:
  - `POST /predict` - Single & batch predictions
  - `GET /past-predictions` - Query prediction history with filters
  - `GET /healthz` - Health check

### 4. Streamlit Web Application
- **Single Prediction**: Form-based input with real-time results
- **Batch Prediction**: CSV upload for multiple predictions
- **History**: Date range and source filtering (webapp/scheduled/api)

### 5. Grafana Dashboards (2 dashboards, 8 graphs)
- **Ingestion Quality Dashboard**:
  - Valid vs Invalid Samples (10 min)
  - Issues by Type (10 min)
  - Criticality Distribution (30 min)
  - Success Rate % (1 hour)
  
- **Model Drift Dashboard**:
  - Average Predictions (10 min) + Alert
  - Prediction Distribution (30 min)
  - Vote Average Drift (1 hour) + Alert
  - Volume by Source (30 min)

## 🔬 Great Expectations Validation

**7 Validation Rules**:
1. ✅ `overview` - Not null (high severity)
2. ✅ `vote_average` - Between 0-10 (medium)
3. ✅ `vote_count` - >= 0 (medium)
4. ✅ `runtime` - > 0 (low)
5. ✅ `release_date` - Valid and not future (high)
6. ✅ `popularity` - >= 0 (medium)
7. ✅ `genres` - Not null/empty (low)

**Validation Reports**: `data/validation-reports/*.html`

## 🧪 Demo - Generate Data Quality Issues

Run the error generation notebook to create 8 types of data quality issues:

```powershell
# Open notebook
code scripts/generate_data_issues.ipynb

# Or run in Jupyter
jupyter notebook scripts/generate_data_issues.ipynb
```

**8 Error Types Generated**:
1. Missing Required Columns (Critical)
2. NULL Values in Required Fields (High)
3. Invalid Range Values (Medium)
4. Future Release Dates (Medium)
5. Type Mismatches (High)
6. Invalid Categories (Medium)
7. Extreme Outliers (Low)
8. Empty String Values (Medium)

Files saved to `data/raw-data/` - watch them get processed by the ingestion DAG!

## 📂 Project Structure

```
movie-popularity-predictorr/
├── app/
│   ├── api.py              # FastAPI endpoints
│   ├── streamlit_app.py    # Streamlit UI
│   ├── models.py           # SQLAlchemy models
│   ├── train_model.py      # ML model training
│   └── movies.csv          # Dataset
├── dags/
│   ├── data_ingestion_dag.py   # Ingestion pipeline
│   └── prediction_dag.py       # Prediction pipeline
├── data/
│   ├── raw-data/           # Input files (ingested)
│   ├── good-data/          # Valid data
│   ├── bad-data/           # Invalid data
│   └── validation-reports/ # HTML reports
├── monitoring/
│   └── grafana/
│       ├── dashboards/     # 2 JSON dashboards
│       └── provisioning/   # Auto-config
├── scripts/
│   ├── generate_ingestion_data.py    # Split dataset
│   └── generate_data_issues.ipynb    # Error generation
└── docker-compose.yml
```

## 🎬 How to Demo

### 1. Show Data Ingestion in Action
```powershell
# Generate clean data
python scripts/generate_ingestion_data.py --source app/movies.csv --output-dir data/raw-data --num-files 10

# Watch Airflow process files (every 1 min)
# Open: http://localhost:8080
# DAG: movie_data_ingestion_pipeline
```

### 2. Show Great Expectations Catching Errors
```powershell
# Run error generation notebook (creates 8 error files)
# Files will be processed automatically

# View HTML validation reports
explorer data\validation-reports
```

### 3. Show Grafana Real-Time Monitoring
```
1. Open: http://localhost:3000
2. Navigate to: Dashboards → Movie Ops → Ingestion Data Quality
3. Watch graphs update as DAGs run
4. Show: Issue counts, criticality levels, success rates
```

### 4. Show Predictions
```
1. Open: http://localhost:8501
2. Tab 1: Make single prediction
3. Tab 2: Upload CSV for batch predictions
4. Tab 3: View past predictions with filters
```

### 5. Show Database Monitoring
```powershell
docker compose exec postgres_db psql -U airflow -d predictions -c "SELECT issue_type, severity, COUNT(*) as total_issues, SUM(occurrences) as affected_rows FROM monitoring.data_quality_issues GROUP BY issue_type, severity ORDER BY total_issues DESC;"
```

## 📊 Database Schema

### `prediction_history` (Predictions)
- Stores all predictions with features and timestamps
- Queryable by source (webapp/scheduled/api)

### `monitoring.ingestion_runs` (Data Quality)
- Tracks each ingestion run
- Stores: file name, row counts, criticality, validation report URL

### `monitoring.data_quality_issues` (Issues)
- Detailed breakdown of detected issues
- Links to ingestion runs

### `monitoring.prediction_runs` (Prediction Stats)
- Tracks prediction job execution
- Stores: API latency, row counts, errors

## 🛠️ Development

### Run Individual Services
```powershell
# API only
docker compose up api

# Streamlit only  
docker compose up webapp

# Airflow only
docker compose up airflow-webserver airflow-scheduler
```

### Check Logs
```powershell
docker compose logs -f airflow-scheduler  # DAG execution
docker compose logs -f api                # API requests
docker compose logs -f webapp             # Streamlit app
```

### Database Access
```powershell
docker compose exec postgres_db psql -U airflow -d predictions
```

### Create Airflow Admin User
```powershell
docker exec -it movie-popularity-predictor-airflow-scheduler-1 airflow users create --username admin --firstname Admin --lastname User --role Admin --email admin@example.com --password admin
```

## 🔍 Troubleshooting

**DAGs skipping?**
- Check if files exist: `ls data/raw-data/*.csv`
- Generate more files: `python scripts/generate_ingestion_data.py --num-files 10`

**Grafana not showing data?**
- Verify datasource: Configuration → Data Sources → PostgreSQL
- Check database: `docker compose exec postgres_db psql -U airflow -d predictions -c "SELECT COUNT(*) FROM monitoring.ingestion_runs;"`

**API not responding?**
- Check container: `docker compose ps api`
- View logs: `docker compose logs api`

## 📝 Requirements Compliance

✅ **All Course Requirements Met**:
- User interface (Streamlit) with single/batch/history pages
- API service (FastAPI) with predict & past-predictions endpoints
- SQL database (PostgreSQL) with monitoring schema
- Prediction job (Airflow) running every 2 minutes
- Ingestion job (Airflow) running every 1 minute with Great Expectations
- Monitoring dashboards (Grafana) - 2 dashboards, 8 graphs
- Error generation notebook - 8 error types
- Data split script - accepts dataset path, output dir, number of files

**100% Compliance Verified** ✅

## 🎓 Technologies Used

- **Orchestration**: Apache Airflow 2.x
- **Data Validation**: Great Expectations
- **API**: FastAPI
- **UI**: Streamlit
- **Database**: PostgreSQL 13
- **Monitoring**: Grafana
- **Containerization**: Docker Compose
- **ML**: Scikit-learn, TF-IDF
- **ORM**: SQLAlchemy

---

**Project Status**: ✅ Production Ready | 100% Requirements Complete
