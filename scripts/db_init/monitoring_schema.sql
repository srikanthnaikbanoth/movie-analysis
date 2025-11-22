CREATE SCHEMA IF NOT EXISTS monitoring;

CREATE TABLE IF NOT EXISTS monitoring.ingestion_runs (
	id SERIAL PRIMARY KEY,
	dag_run_id VARCHAR(64) NOT NULL,
	task_id VARCHAR(64) NOT NULL,
	file_name VARCHAR(255) NOT NULL,
	total_rows INTEGER NOT NULL,
	valid_rows INTEGER NOT NULL,
	invalid_rows INTEGER NOT NULL,
	criticality VARCHAR(16) NOT NULL,
	status VARCHAR(16) NOT NULL,
	validation_report_url VARCHAR(512),
	detected_issues JSONB,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS monitoring.data_quality_issues (
	id SERIAL PRIMARY KEY,
	ingestion_run_id INTEGER NOT NULL REFERENCES monitoring.ingestion_runs(id) ON DELETE CASCADE,
	issue_type VARCHAR(64) NOT NULL,
	severity VARCHAR(16) NOT NULL,
	affected_columns VARCHAR(256),
	occurrences INTEGER NOT NULL,
	sample_values JSONB,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS monitoring.prediction_runs (
	id SERIAL PRIMARY KEY,
	dag_run_id VARCHAR(64) NOT NULL,
	file_name VARCHAR(255),
	rows_predicted INTEGER NOT NULL,
	source VARCHAR(32) NOT NULL,
	status VARCHAR(16) NOT NULL,
	error_message TEXT,
	api_latency_ms REAL,
	request_count INTEGER NOT NULL DEFAULT 0,
	payload JSONB,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_ingestion_runs_created_at ON monitoring.ingestion_runs(created_at);
CREATE INDEX IF NOT EXISTS idx_data_quality_issues_run ON monitoring.data_quality_issues(ingestion_run_id);
CREATE INDEX IF NOT EXISTS idx_prediction_runs_created_at ON monitoring.prediction_runs(created_at);
