# Movie Popularity Predictor

A complete MLOps pipeline for predicting movie popularity with data ingestion, validation, model serving, and real-time monitoring.

## 📋 Table of Contents
- [Project Overview](#project-overview)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Prerequisites](#prerequisites)
- [Local Setup Instructions](#local-setup-instructions)
- [Running the Application](#running-the-application)
- [Accessing the Services](#accessing-the-services)
- [Project Structure](#project-structure)
- [Testing the Pipeline](#testing-the-pipeline)
- [Troubleshooting](#troubleshooting)

## 🎯 Project Overview

End-to-end machine learning system featuring:

- **Data Ingestion Pipeline**: Airflow DAG validates incoming movie data using Great Expectations, routes good/bad data, and sends Teams alerts
- **Data Quality Monitoring**: Criticality-based alerts (HIGH/MEDIUM/LOW), HTML validation reports, database tracking
- **Model Training**: Random Forest model trained on movie features (overview text, ratings, vote counts)
- **Prediction API**: FastAPI service with endpoints for single/batch predictions and historical data
- **User Interface**: Streamlit webapp for interactive predictions and past results viewing
- **Real-time Monitoring**: 4 Grafana dashboards tracking data quality, prediction performance, and model drift
- **Automated Predictions**: Scheduled DAG processes validated data and saves predictions

## 🏗️ Architecture

**Microservices:**
- `postgres_db`: PostgreSQL database (Airflow metadata + predictions)
- `predictions_db`: PostgreSQL database (predictions, monitoring tables)
- `airflow-webserver`: Airflow UI (port 8080)
- `airflow-scheduler`: DAG orchestration engine
- `airflow-init`: Database initialization
- `app-init`: Model training service
- `api`: FastAPI prediction service (port 8000)
- `webapp`: Streamlit UI (port 8502)
- `grafana`: Monitoring dashboards (port 3000)

## 🛠️ Technology Stack

- **Orchestration**: Apache Airflow 2.7
- **Data Validation**: Great Expectations
- **API**: FastAPI
- **Frontend**: Streamlit
- **Databases**: PostgreSQL 13
- **Monitoring**: Grafana
- **Alerting**: Microsoft Teams Webhooks
- **ML**: Scikit-learn, NLTK (TF-IDF)
- **Containerization**: Docker & Docker Compose

## ⚙️ Prerequisites

Before running this project, ensure you have:

1. **Docker Desktop** installed and running
   - Windows: [Download Docker Desktop](https://www.docker.com/products/docker-desktop/)
   - Minimum 4GB RAM allocated to Docker
   - Enable WSL 2 backend (Windows)

2. **Git** (to clone repository)

3. **Microsoft Teams** (optional, for alerts)
   - Power Automate workflow with webhook URL
   - Channel configured for data quality alerts

## 🚀 Local Setup Instructions

### Step 1: Clone the Repository

```bash
git clone https://github.com/srikanthnaikbanoth/movie-analysis.git
cd movie-popularity-predictorr
```

### Step 2: Configure Environment Variables

The `.env` file already exists with default configuration. **No changes needed unless customizing.**

**Default credentials:**
```bash
POSTGRES_USER=airflow
POSTGRES_PASSWORD=airflow
POSTGRES_DB=airflow
PREDICTIONS_DB_HOST=predictions_db
PREDICTIONS_DB_PORT=5432
PREDICTIONS_DB_NAME=predictions
PREDICTIONS_DB_USER=predictions_user
PREDICTIONS_DB_PASSWORD=predictions_pass
AIRFLOW_UID=50000
```

**Optional - Teams Webhook:**
If you want Teams alerts, update this line in `.env`:
```bash
TEAMS_WEBHOOK_URL=<your-power-automate-workflow-webhook-url>
```

### Step 3: Prepare Data Files

Generate test data files:

```bash
python scripts/generate_ingestion_data.py --num-files 5
```

This creates `raw_movies_001.csv` through `raw_movies_005.csv` in `data/raw-data/`.

**Optional - Generate error samples:**
Run the error generation notebook to create test files with data quality issues:
```bash
jupyter notebook scripts/generate_data_issues.ipynb
```

### Step 4: Create Required Directories

```bash
# Windows PowerShell
New-Item -ItemType Directory -Force -Path .\logs, .\plugins, .\data\raw-data, .\data\good-data, .\data\bad-data, .\data\ingested-archive, .\data\validation-reports
```

## 🎬 Running the Application

### Start All Services

```bash
docker compose up -d
```

**Initial startup takes 3-5 minutes** as it:
- Pulls Docker images
- Initializes Airflow database
- Trains the ML model
- Starts all services

### Check Service Status

```bash
docker compose ps
```

All services should show `Up` status.

### View Logs

```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f airflow-scheduler
docker compose logs -f api
docker compose logs -f webapp
```

### Stop All Services

```bash
docker compose down
```

**To remove all data (fresh start):**
```bash
docker compose down -v
```

## 🌐 Accessing the Services

Once all containers are running:

| Service | URL | Credentials | Description |
|---------|-----|-------------|-------------|
| **Airflow** | http://localhost:8080 | Username: `airflow`<br>Password: `airflow` | DAG management, monitoring pipeline runs |
| **Streamlit** | http://localhost:8502 | None | Interactive predictions, batch upload, history viewer |
| **FastAPI** | http://localhost:8000/docs | None | Swagger UI for API testing |
| **Grafana** | http://localhost:3000 | Username: `admin`<br>Password: `admin` | Data quality & model monitoring dashboards |

## 📁 Project Structure

```
movie-popularity-predictorr/
├── app/                          # Application services
│   ├── api.py                   # FastAPI prediction endpoints
│   ├── streamlit_app.py         # Streamlit UI (3 tabs)
│   ├── train_model.py           # Model training script
│   ├── models.py                # SQLAlchemy ORM models
│   ├── db.py                    # Database connection
│   └── nlp_utils.py             # Text preprocessing utilities
│
├── dags/                         # Airflow DAGs
│   ├── data_ingestion_dag.py    # Validation + routing (every 1 min)
│   └── prediction_dag.py        # Scheduled predictions (every 2 min)
│
├── data/                         # Data storage
│   ├── raw-data/                # Incoming CSV files
│   ├── good-data/               # Validated files
│   ├── bad-data/                # Invalid files
│   ├── ingested-archive/        # Processed originals
│   └── validation-reports/      # HTML reports
│
├── scripts/                      # Utilities
│   ├── generate_ingestion_data.py    # Split dataset into files
│   ├── generate_data_issues.ipynb    # Create error samples
│   └── db_init/init.sql              # Database schema
│
├── monitoring/grafana/          # Grafana configuration
│   └── dashboards/              # 4 JSON dashboard files
│
├── docker-compose.yml           # Service orchestration
├── Dockerfile.airflow           # Airflow container
├── Dockerfile.app               # App services container
├── requirements.txt             # Python dependencies
└── .env                         # Environment variables
```

## 🧪 Testing the Pipeline

### 1. Verify Airflow DAGs

1. Open http://localhost:8080
2. Login with `airflow/airflow`
3. Check DAGs are enabled:
   - `movie_data_ingestion_pipeline` (runs every 1 minute)
   - `movie_prediction_job` (runs every 2 minutes)

### 2. Test Data Ingestion

Copy a CSV file to trigger ingestion:

```bash
# Copy good data
Copy-Item data\raw-data\raw_movies_001.csv data\raw-data\test_file.csv
```

**What happens:**
1. Airflow detects new file within 1 minute
2. Great Expectations validates data
3. Valid rows → `data/good-data/`
4. Invalid rows → `data/bad-data/`
5. HTML report → `data/validation-reports/`
6. Teams alert sent (if configured)
7. Statistics saved to `monitoring.ingestion_runs` table

### 3. Test Predictions

**Single Prediction (Streamlit):**
1. Open http://localhost:8502
2. Go to "Single Prediction" tab
3. Fill form:
   - Overview: "An epic sci-fi adventure"
   - Vote Average: 7.5
   - Vote Count: 1000
4. Click "Predict Popularity"

**Batch Upload:**
1. Go to "Batch Prediction" tab
2. Upload CSV with columns: `overview`, `vote_average`, `vote_count`
3. Download results

**API (Swagger UI):**
1. Open http://localhost:8000/docs
2. Try `/predict` endpoint
3. View `/past-predictions` with filters

### 4. View Monitoring Dashboards

1. Open http://localhost:3000
2. Login with `admin/admin`
3. Navigate to dashboards:
   - **Ingestion Quality**: Invalid row %, issues by severity
   - **Prediction Performance**: API latency, success rate
   - **Model Drift**: Prediction distributions, feature drift
   - **Data Quality**: Real-time validation metrics

## 🔧 Troubleshooting

### Issue: Containers won't start

```bash
# Check Docker is running
docker --version

# Check port conflicts
netstat -ano | findstr "8080 8000 8502 3000 5432 5433"

# View detailed errors
docker compose logs
```

### Issue: Airflow shows "Dag Import Errors"

```bash
# Restart scheduler
docker compose restart airflow-scheduler

# Check DAG syntax
docker compose exec airflow-scheduler python /opt/airflow/dags/data_ingestion_dag.py
```

### Issue: Model not found

```bash
# Retrain model
docker compose run --rm app-init python /app/train_model.py

# Check model file exists
docker compose exec api ls -la /app/*.joblib
```

### Issue: Database connection errors

```bash
# Restart databases
docker compose restart postgres_db predictions_db

# Check database health
docker compose exec predictions_db pg_isready -U predictions_user
```

### Issue: Teams alerts not working

1. Verify webhook URL in `.env`
2. Check Power Automate workflow is enabled
3. Confirm "Post as" is set to "Flow bot"
4. View alert logs:
```bash
docker compose logs -f airflow-scheduler | findstr "Teams"
```

### Issue: Out of disk space

```bash
# Remove unused Docker resources
docker system prune -a --volumes

# Remove old logs
Remove-Item -Recurse -Force .\logs\*
```

## 📊 Default DAG Schedules

- **Data Ingestion**: `*/1 * * * *` (every 1 minute)
- **Predictions**: `*/2 * * * *` (every 2 minutes)

**To change schedules**, edit the `schedule` parameter in:
- `dags/data_ingestion_dag.py`
- `dags/prediction_dag.py`

Then restart Airflow:
```bash
docker compose restart airflow-scheduler airflow-webserver
```

## 📝 Development Notes

- **Model retraining**: Run `docker compose run --rm app-init`
- **Database reset**: `docker compose down -v && docker compose up -d`
- **Add new validations**: Edit `_evaluate_rows()` in `data_ingestion_dag.py`
- **Customize dashboards**: Edit JSON files in `monitoring/grafana/dashboards/`

---

**For questions or issues, check the logs first:**
```bash
docker compose logs -f [service-name]
```
