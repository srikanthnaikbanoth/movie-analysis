#!/usr/bin/env bash
set -euo pipefail

# This script runs only on first-time initialization of the Postgres volume.
# It creates a dedicated 'predictions' database and the prediction_history table.

echo "Ensuring predictions database exists..."
DB_EXISTS=$(psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "SELECT 1 FROM pg_database WHERE datname='predictions'")
if [[ "$DB_EXISTS" != "1" ]]; then
  psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "CREATE DATABASE predictions;"
  echo "Created database 'predictions'."
else
  echo "Database 'predictions' already exists."
fi

echo "Ensuring prediction_history table exists in 'predictions'..."
psql -U "$POSTGRES_USER" -d predictions -v ON_ERROR_STOP=1 <<'SQL'
CREATE TABLE IF NOT EXISTS prediction_history (
  id SERIAL PRIMARY KEY,
  request_id VARCHAR(64) NOT NULL DEFAULT 'legacy',
  source VARCHAR(32) NOT NULL DEFAULT 'webapp',
  file_name VARCHAR(255),
  record_index INTEGER NOT NULL DEFAULT 0,
  overview TEXT NOT NULL,
  vote_average REAL NOT NULL,
  vote_count INTEGER NOT NULL,
  predicted_popularity REAL NOT NULL,
  prediction_time TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  payload JSONB
);
ALTER TABLE prediction_history
  ALTER COLUMN overview SET NOT NULL,
  ALTER COLUMN vote_average SET NOT NULL,
  ALTER COLUMN vote_count SET NOT NULL,
  ALTER COLUMN predicted_popularity SET NOT NULL;
ALTER TABLE prediction_history
  ADD COLUMN IF NOT EXISTS request_id VARCHAR(64) NOT NULL DEFAULT 'legacy',
  ADD COLUMN IF NOT EXISTS source VARCHAR(32) NOT NULL DEFAULT 'webapp',
  ADD COLUMN IF NOT EXISTS file_name VARCHAR(255),
  ADD COLUMN IF NOT EXISTS record_index INTEGER NOT NULL DEFAULT 0,
  ADD COLUMN IF NOT EXISTS payload JSONB;
CREATE INDEX IF NOT EXISTS idx_prediction_history_request_id ON prediction_history(request_id);
CREATE INDEX IF NOT EXISTS idx_prediction_history_source ON prediction_history(source);
CREATE INDEX IF NOT EXISTS idx_prediction_history_time ON prediction_history(prediction_time);
SQL

echo "Predictions database initialization complete."

