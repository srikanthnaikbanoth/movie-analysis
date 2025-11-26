# Movie Popularity Predictor - MLOps Pipeline

A production-ready MLOps system for predicting movie popularity using Apache Airflow, Great Expectations, FastAPI, Streamlit, and Grafana monitoring.

## 🎯 Project Overview

This project implements a complete end-to-end machine learning operations pipeline that:
- **Ingests** movie data from Excel files with automated validation
- **Validates** data quality using Great Expectations with 7 validation rules
- **Trains** Random Forest models for popularity prediction
- **Serves** predictions through REST API endpoints
- **Monitors** data quality, model drift, and prediction metrics in real-time
- **Alerts** stakeholders via Microsoft Teams webhooks on quality issues

## 🏗️ Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Excel Files   │────▶│  Airflow DAGs    │────▶│   PostgreSQL    │
│  (Raw Data)     │     │  - Ingestion     │     │   (Metadata)    │
└─────────────────┘     │  - Prediction    │     └─────────────────┘
                        └──────────────────┘              │
                                │                         │
                    ┌───────────┴───────────┐            │
                    │                       │            │
            ┌───────▼────────┐    ┌────────▼──────┐     │
            │ Great          │    │ ML Model      │     │
            │ Expectations   │    │ Training      │     │
            │ Validation     │    │ (Random Forest)│     │
            └───────┬────────┘    └────────┬──────┘     │
                    │                      │            │
                    │              ┌───────▼──────┐     │
                    └─────────────▶│   FastAPI    │     │
                                   │   (Port 8000)│     │
                                   └───────┬──────┘     │
                                           │            │
                    ┌──────────────────────┼────────────┘
                    │                      │
            ┌───────▼────────┐    ┌────────▼──────┐
            │   Streamlit    │    │    Grafana    │
            │   (Port 8502)  │    │  (Port 3000)  │
            │   - Upload     │    │  - Dashboards │
            │   - Predict    │    │  - Monitoring │
            │   - Monitor    │    │  - Alerts     │
            └────────────────┘    └───────────────┘
```

## ✨ Features

### 📊 Data Ingestion Pipeline
- Automated Excel file processing from `data/raw-data/`
- Parallel task execution using Airflow TaskGroups
- Schema validation and data type checks
- Good/bad data routing with archival
- HTML validation reports with detailed error logs
- Microsoft Teams webhook alerting

### 🔍 Data Quality Validation (Great Expectations)
Seven comprehensive validation rules:
1. **Required Columns** - Ensures budget, revenue, vote_average exist
2. **Non-NULL Constraints** - Validates critical fields are populated
3. **Value Ranges** - Budget > 0, Runtime 10-300 min, Vote 0-10
4. **Date Validation** - Release dates not in future
5. **Type Validation** - Numeric columns contain valid numbers
6. **Category Validation** - Valid language codes and status values
7. **Outlier Detection** - Flags extreme budget/runtime/vote count values

### 🤖 Model Training & Prediction
- Random Forest Regressor with optimized hyperparameters
- Features: budget, revenue, runtime, vote_average, vote_count, year
- Automated model persistence and versioning
- Batch prediction support via DAG
- Real-time prediction API endpoints

### 🌐 REST API (FastAPI)
- `GET /` - Health check
- `POST /predict` - Single movie prediction
- `POST /predict/batch` - Batch predictions with file upload
- Automatic data validation and error handling
- Interactive Swagger UI documentation at `/docs`

### 📱 Streamlit Web Interface
Three interactive tabs:
1. **Upload Tab** - Drag-and-drop Excel file upload for batch processing
2. **Predict Tab** - Manual feature input for single predictions
3. **Monitor Tab** - Real-time data quality and prediction statistics

### 📈 Grafana Monitoring
**Dashboard 1: Ingestion Data Quality Monitoring**
- Valid vs Invalid Data Samples (timeseries)
- Data Quality Issues by Type (bar gauge)
- Data Quality Criticality Distribution
- Ingestion Success Rate %

**Dashboard 2: Model Drift & Prediction Monitoring**
- Average Predicted Popularity (drift detection)
- Prediction Distribution (histogram)
- Input Feature Drift: Vote Average
- Prediction Volume by Source

Auto-refresh every 10 seconds with color-coded thresholds.

## 🛠️ Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Orchestration | Apache Airflow 2.x | Workflow automation & scheduling |
| Data Validation | Great Expectations | Data quality & schema validation |
| Database | PostgreSQL 14 | Metadata & monitoring storage |
| API | FastAPI | RESTful prediction endpoints |
| Frontend | Streamlit | Interactive web interface |
| Monitoring | Grafana 10.4.5 | Real-time dashboards & alerts |
| ML Framework | scikit-learn | Random Forest modeling |
| Containerization | Docker Compose | Service orchestration |

## 🚀 Quick Start

### Prerequisites
- Docker Desktop installed and running
- At least 8GB RAM available
- Ports available: 8080, 8000, 8502, 3000, 5433

### Installation

1. **Clone the repository**
```powershell
git clone https://github.com/srikanthnaikbanoth/movie-analysis.git
cd movie-analysis
```

2. **Start all services**
```powershell
docker compose up -d
```

3. **Wait for initialization** (2-3 minutes)
```powershell
docker compose ps
```

All services should show "healthy" or "running" status.

### Access Services

| Service | URL | Credentials |
|---------|-----|-------------|
| Airflow Web UI | http://localhost:8080 | Username: `airflow`<br>Password: `airflow` |
| FastAPI Docs | http://localhost:8000/docs | No authentication |
| Streamlit App | http://localhost:8502 | No authentication |
| Grafana Dashboards | http://localhost:3000 | Username: `admin`<br>Password: `admin` |
| PostgreSQL | localhost:5433 | Username: `airflow`<br>Password: `airflow`<br>Database: `airflow` |

## 📁 Project Structure

```
movie-popularity-predictorr/
├── app/
│   ├── api.py                      # FastAPI application
│   ├── streamlit_app.py            # Streamlit web interface
│   ├── train_model.py              # Model training script
│   ├── models.py                   # Database models
│   └── nlp_utils.py                # Text processing utilities
├── dags/
│   ├── data_ingestion_dag.py       # Main ingestion pipeline
│   └── prediction_dag.py           # Batch prediction pipeline
├── data/
│   ├── raw-data/                   # Input Excel files
│   ├── good-data/                  # Validated data
│   ├── bad-data/                   # Invalid data
│   ├── processed-data/             # Prediction outputs
│   └── validation-reports/         # Great Expectations reports
├── monitoring/
│   └── grafana/
│       ├── dashboards/             # JSON dashboard definitions
│       └── provisioning/           # Auto-provisioning configs
├── scripts/
│   ├── generate_data_issues.ipynb  # Error generation notebook
│   └── init_monitoring_tables.py   # Database initialization
├── docker-compose.yml              # Service orchestration
├── Dockerfile.airflow              # Airflow container image
├── Dockerfile.app                  # App container image
└── requirements.txt                # Python dependencies
```

## 🔄 DAG Workflows

### Data Ingestion DAG (`movie_data_ingestion_pipeline`)
**Schedule:** Manual trigger
**Tasks:**
1. `check_new_files` - Scans `data/raw-data/` for Excel files
2. `validate_data_quality` - TaskGroup with parallel validation:
   - `validate_required_columns`
   - `validate_non_null_values`
   - `validate_value_ranges`
   - `validate_date_constraints`
   - `validate_data_types`
   - `validate_categories`
   - `validate_outliers`
3. `generate_validation_report` - Creates HTML report
4. `route_data` - Separates good/bad data
5. `archive_processed_files` - Moves to `ingested-archive/`
6. `send_teams_alert` - Notifies on quality issues

### Prediction DAG (`movie_prediction_job`)
**Schedule:** Manual trigger
**Tasks:**
1. `load_prediction_manifest` - Reads job configuration
2. `run_batch_prediction` - Executes model inference
3. `save_predictions` - Persists results to database
4. `generate_prediction_report` - Creates summary report

## 📊 Data Quality Rules

| Rule | Severity | Description |
|------|----------|-------------|
| Required Columns | Critical | budget, revenue, vote_average must exist |
| Non-NULL Values | High | revenue, runtime, original_language required |
| Value Ranges | Medium | Budget > 0, Runtime 10-300, Vote 0-10 |
| Future Dates | Medium | Release date must be in past |
| Type Validation | High | Numeric columns must contain numbers |
| Valid Categories | Medium | Language codes & status must be valid |
| Outlier Detection | Low | Flags extreme values for review |

## 🔧 Configuration

### Environment Variables
Set in `docker-compose.yml`:
- `AIRFLOW__DATABASE__SQL_ALCHEMY_CONN` - PostgreSQL connection
- `AIRFLOW__CORE__EXECUTOR` - LocalExecutor for parallel tasks
- `AIRFLOW__CORE__LOAD_EXAMPLES` - Set to False
- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` - Database credentials

### Teams Webhook
Update in `dags/data_ingestion_dag.py`:
```python
TEAMS_WEBHOOK_URL = "YOUR_WEBHOOK_URL_HERE"
```

## 📈 Monitoring & Alerts

### Database Tables
- `data_quality_log` - Validation results and error details
- `model_predictions` - Prediction history and features
- `pipeline_execution` - DAG run metadata

### Alert Thresholds
- **Data Quality:** Alert when >10% samples fail validation
- **Model Drift:** Alert when avg prediction changes >20%
- **Feature Drift:** Alert when vote_average deviates >1.5 std

## 🧪 Testing

### Generate Test Data with Errors
```powershell
# Open Jupyter notebook
jupyter notebook scripts/generate_data_issues.ipynb
```

Execute all cells to generate 8 CSV files with different error types:
1. Missing columns
2. NULL values
3. Invalid ranges
4. Future dates
5. Type mismatches
6. Invalid categories
7. Extreme outliers
8. Empty strings

### Run Ingestion Pipeline
1. Copy generated CSVs to `data/raw-data/`
2. Navigate to Airflow UI (http://localhost:8080)
3. Trigger `movie_data_ingestion_pipeline` DAG
4. Monitor validation reports in `data/validation-reports/`
5. Check Teams channel for alerts
6. View metrics in Grafana dashboards

## 🐛 Troubleshooting

### Services won't start
```powershell
docker compose down -v
docker network prune -f
docker compose up -d
```

### Check service logs
```powershell
docker compose logs -f [service-name]
# Example: docker compose logs -f airflow-scheduler
```

### Database connection issues
```powershell
docker compose exec postgres_db psql -U airflow -d airflow
```

### Clear all data and restart
```powershell
docker compose down -v
Remove-Item -Recurse -Force logs/*, data/good-data/*, data/bad-data/*
docker compose up -d
```

## 📝 API Usage Examples

### Single Prediction
```bash
curl -X POST "http://localhost:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{
    "budget": 150000000,
    "revenue": 500000000,
    "runtime": 148,
    "vote_average": 7.5,
    "vote_count": 10000,
    "release_year": 2023
  }'
```

### Batch Prediction
```bash
curl -X POST "http://localhost:8000/predict/batch" \
  -F "file=@movies.xlsx"
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is part of an MLOps course demonstration.

## 👥 Authors

- **Srikanth Naik Banoth** - [GitHub](https://github.com/srikanthnaikbanoth)

## 🙏 Acknowledgments

- Apache Airflow community
- Great Expectations team
- FastAPI and Streamlit frameworks
- scikit-learn contributors

## 📞 Support

For issues and questions:
- Create an issue in the GitHub repository
- Review documentation in `docs/` folder
- Check Airflow logs for DAG failures

---

**Project Status:** ✅ Production Ready | **Compliance:** 100% | **Last Updated:** November 26, 2025
