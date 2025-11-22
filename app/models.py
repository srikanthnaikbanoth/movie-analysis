"""SQLAlchemy ORM models shared across services."""

from __future__ import annotations

from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import JSONB

from app.db import Base


class PredictionRecord(Base):
    __tablename__ = "prediction_history"

    id = Column(Integer, primary_key=True)
    request_id = Column(String(64), nullable=False, index=True)
    source = Column(String(32), nullable=False, index=True)
    file_name = Column(String(255), nullable=True)
    record_index = Column(Integer, nullable=False, default=0)
    overview = Column(Text, nullable=False)
    vote_average = Column(Float, nullable=False)
    vote_count = Column(Integer, nullable=False)
    predicted_popularity = Column(Float, nullable=False)
    prediction_time = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    payload = Column(JSONB, nullable=True)


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"
    __table_args__ = {"schema": "monitoring"}

    id = Column(Integer, primary_key=True)
    dag_run_id = Column(String(64), nullable=False, index=True)
    task_id = Column(String(64), nullable=False)
    file_name = Column(String(255), nullable=False)
    total_rows = Column(Integer, nullable=False)
    valid_rows = Column(Integer, nullable=False)
    invalid_rows = Column(Integer, nullable=False)
    criticality = Column(String(16), nullable=False)
    status = Column(String(16), nullable=False)
    validation_report_url = Column(String(512), nullable=True)
    detected_issues = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)


class DataQualityIssue(Base):
    __tablename__ = "data_quality_issues"
    __table_args__ = {"schema": "monitoring"}

    id = Column(Integer, primary_key=True)
    ingestion_run_id = Column(Integer, ForeignKey("monitoring.ingestion_runs.id", ondelete="CASCADE"), nullable=False)
    issue_type = Column(String(64), nullable=False)
    severity = Column(String(16), nullable=False)
    affected_columns = Column(String(256), nullable=True)
    occurrences = Column(Integer, nullable=False)
    sample_values = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)


class PredictionRun(Base):
    __tablename__ = "prediction_runs"
    __table_args__ = {"schema": "monitoring"}

    id = Column(Integer, primary_key=True)
    dag_run_id = Column(String(64), nullable=False, index=True)
    file_name = Column(String(255), nullable=True)
    rows_predicted = Column(Integer, nullable=False)
    source = Column(String(32), nullable=False)
    status = Column(String(16), nullable=False)
    error_message = Column(Text, nullable=True)
    api_latency_ms = Column(Float, nullable=True)
    request_count = Column(Integer, nullable=False, default=0)
    payload = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
