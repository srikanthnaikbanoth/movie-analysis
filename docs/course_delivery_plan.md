# Data Science In Production Delivery Plan

## Objectives
- Implement every mandatory component from the course brief (UI, API, DB, ingestion, prediction, monitoring).
- Replace ad-hoc data quality logic with Great Expectations and persist monitoring stats into PostgreSQL.
- Provide Grafana dashboards and alerting hooked to the monitoring tables.
- Document supporting assets (error-generation notebook, dataset split script, runbooks).

## Workstreams & Key Tasks

### 1. Database & Persistence Layer
- Introduce SQLAlchemy models for `prediction_history`, `monitoring.ingestion_runs`, `monitoring.prediction_runs`, and `monitoring.data_quality_issues`.
- Create Alembic-style SQL scripts (or idempotent DDL) executed during container init.
- Centralise DB access helpers shared by API, Airflow tasks, and Streamlit.

### 2. API (FastAPI)
- Extend `/predict` to accept both single payloads and batch payloads in one call, with a `source` attribute (webapp, scheduled).
- Add `/past-predictions` with query params: `start_date`, `end_date`, `source`.
- Persist every request/response through SQLAlchemy and return structured errors when validation fails.
- Provide health endpoint exposing DB + model readiness for Grafana probes.

### 3. Streamlit Webapp
- Single prediction form: same fields, highlights response inline.
- Multi prediction: CSV upload -> preview -> single API batch call (no per-row API loop).
- History tab: date range picker + source filter; renders exactly what the API `/past-predictions` returns.
- Display on-demand predictions table immediately after `/predict` response (features + prediction).

### 4. Data Ingestion DAG (Airflow)
- Tasks: `read_data` (random raw file), `validate_data` (Great Expectations checkpoint), `save_statistics` (insert summary rows), `send_alerts` (Teams/webhook message with severity + HTML link), `split_and_save_data` (route to good/bad folders, split mixed files).
- Generate GE Data Docs artifacts and upload/move them somewhere accessible (e.g., `data/validation-reports`). Include the link in alert payloads.
- Run every minute (or configurable) and use Sensors/ExternalTask markers to avoid overlapping runs.

### 5. Prediction DAG (Airflow)
- `check_for_new_data`: diff manifest vs. `good-data` to determine new files; mark DAG run `SKIPPED` via `AirflowSkipException` when nothing is new.
- `make_predictions`: batch file contents and call the FastAPI endpoint once per file; ensure idempotency by retaining manifest and moving processed files into `processed-data`.
- Insert monitoring stats (row counts, success/failure) per file into `monitoring.prediction_runs`.
- Handle large backlogs via chunking (e.g., process max N files per run, carry remainder via manifest).

### 6. Monitoring Dashboards (Grafana)
- Datasource provisioning for PostgreSQL monitoring schema.
- Dashboard 1: Ingested data quality (4 unique panels, thresholds, alerts – e.g., invalid rows %, errors by type, ingestion latency, files per minute).
- Dashboard 2: Prediction/data drift (4 panels – e.g., avg popularity per source over time, vote_average drift vs baseline, prediction volume, API latency/failed calls).
- Alerting rules triggered when KPIs breach defined thresholds.

### 7. Data Quality Assets
- Notebook `scripts/generate_data_issues.ipynb`: generate ≥7 error types with markdown + code cells demonstrating each case and resulting dataset.
- Script `scripts/generate_ingestion_data.py`: refactor to accept CLI args (`--source`, `--output-dir`, `--num-files`, `--rows-per-file`, `--seed`) and produce files in `data/raw-data`.

### 8. Documentation & Ops
- Update `README.MD` with end-to-end run instructions, architecture diagram reference, DAG descriptions, troubleshooting tips.
- Provide runbook for spinning up/down Docker Compose stack and verifying health (API, Streamlit, Airflow, Grafana).
- Describe alert/webhook configuration and environment variables needed (Teams webhook, API URL overrides, etc.).

## Sequence & Milestones
1. Schema & DB utilities → prerequisite for API/DAG changes.
2. API & Streamlit updates → unblock ingestion/prediction storing richer metadata.
3. GE integration & ingestion DAG rewrite → ensures validated good/bad flows.
4. Prediction DAG batching & monitoring instrumentation.
5. Grafana dashboards & alerts once monitoring tables emit data.
6. Final polish: notebooks, scripts, README, verification suites.

## Dependencies & Assumptions
- Great Expectations artefacts stored under `data/great_expectations` and mounted in Airflow containers.
- Teams webhook URL passed via `TEAMS_WEBHOOK_URL`; when unset, alerts log locally.
- Grafana + Postgres share credentials defined in `.env`/docker-compose.
- Processing rate vs dataset size handled through manifest chunking to prevent heartbeat timeouts.
