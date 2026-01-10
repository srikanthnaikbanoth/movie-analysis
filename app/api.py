from pathlib import Path
import joblib
import re
import os
from datetime import datetime
from enum import Enum
from statistics import mean
from typing import List, Optional, Tuple, Union
from uuid import uuid4

import pandas as pd
from fastapi import Body, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, validator
from scipy.sparse import hstack
from sqlalchemy import text

try:
    from app.nlp_utils import get_language_tools, ensure_nltk_data
except ImportError:  # pragma: no cover - allows running as a script
    from nlp_utils import get_language_tools, ensure_nltk_data

try:
    from app.train_model import train_model, MODEL_PATH, TFIDF_PATH, TrainingError
except ImportError:  # pragma: no cover - allows running via python -m
    from train_model import train_model, MODEL_PATH, TFIDF_PATH, TrainingError

try:
    from app.db import Base, get_engine, session_scope
    from app.models import PredictionRecord
except ImportError:  # pragma: no cover - when running as script
    from db import Base, get_engine, session_scope  # type: ignore
    from models import PredictionRecord  # type: ignore


DEFAULT_MODEL_PATH = Path(MODEL_PATH)
DEFAULT_TFIDF_PATH = Path(TFIDF_PATH)

MODEL_PATH = Path(os.getenv('MODEL_PATH', str(DEFAULT_MODEL_PATH)))
TFIDF_PATH = Path(os.getenv('TFIDF_PATH', str(DEFAULT_TFIDF_PATH)))


class PredictionSource(str, Enum):
    WEBAPP = "webapp"
    SCHEDULED = "scheduled"
    API = "api"
    UNKNOWN = "unknown"


class PredictionRecordPayload(BaseModel):
    overview: str = Field(..., min_length=1)
    vote_average: float = Field(..., ge=0, le=10)
    vote_count: int = Field(..., ge=0)


class PredictionRequest(BaseModel):
    records: List[PredictionRecordPayload]
    source: PredictionSource = PredictionSource.WEBAPP
    file_name: Optional[str] = None
    request_id: Optional[str] = None

    @validator("records")
    def validate_records(cls, value: List[PredictionRecordPayload]):
        if not value:
            raise ValueError("records must contain at least one row")
        return value


class LegacyPredictionRequest(PredictionRecordPayload):
    source: Optional[PredictionSource] = PredictionSource.WEBAPP
    file_name: Optional[str] = None


class PredictionRecordResponse(BaseModel):
    record_index: int
    overview: str
    vote_average: float
    vote_count: int
    predicted_popularity: float
    prediction_time: Optional[str] = None


class PredictionSummary(BaseModel):
    count: int
    mean_prediction: Optional[float]
    max_prediction: Optional[float]
    min_prediction: Optional[float]


class PredictionResponse(BaseModel):
    request_id: str
    source: PredictionSource
    file_name: Optional[str]
    predictions: List[PredictionRecordResponse]
    summary: PredictionSummary
    predicted_popularity: Optional[float] = None  # backwards compatibility


class PastPredictionResponse(BaseModel):
    items: List[PredictionRecordResponse]


app = FastAPI(
    title="Movie Popularity Predictor API",
    description="Predicts movie popularity based on overview and vote metrics.",
    version="2.0.0"
)


def _load_model_artifacts() -> Tuple[object, object]:
    """Load the model artefacts, training them if they do not exist."""

    missing = [path for path in (MODEL_PATH, TFIDF_PATH) if not path.exists()]
    if missing:
        print(" Model artefacts missing; triggering training run...")
        try:
            train_model()
        except TrainingError as exc:
            print(f" Training failed while creating artefacts: {exc}")
            raise

    try:
        model_obj = joblib.load(MODEL_PATH)
        vectorizer_obj = joblib.load(TFIDF_PATH)
        print(" Model and TF-IDF vectorizer loaded successfully.")
        return model_obj, vectorizer_obj
    except FileNotFoundError as exc:
        print(f" FATAL ERROR: Required artefact not found after training: {exc}")
        raise
    except Exception as exc:
        print(f" An error occurred while loading the model files: {exc}")
        raise


ensure_nltk_data()
lemmatizer, stop_words = get_language_tools()
model, tfidf_vectorizer = _load_model_artifacts()

try:
    Base.metadata.create_all(bind=get_engine())
except Exception as exc:  # pragma: no cover - DB might be offline during local tests
    print(f" Warning: Unable to auto-create tables via SQLAlchemy: {exc}")

def clean_text(text: Optional[str]) -> str:
    if not isinstance(text, str):
        return ""
    text = re.sub(r'[^a-zA-Z\s]', '', text).lower()
    tokens = text.split()
    cleaned_tokens = [lemmatizer.lemmatize(w) for w in tokens if w not in stop_words]
    return " ".join(cleaned_tokens)


def clean_text(text: Optional[str]) -> str:
    if not isinstance(text, str):
        return ""
    text = re.sub(r'[^a-zA-Z\s]', '', text).lower()
    tokens = text.split()
    cleaned_tokens = [lemmatizer.lemmatize(w) for w in tokens if w not in stop_words]
    return " ".join(cleaned_tokens)


def _build_batch_request(payload: Union[PredictionRequest, LegacyPredictionRequest]) -> PredictionRequest:
    if isinstance(payload, PredictionRequest):
        return payload

    return PredictionRequest(
        records=[
            PredictionRecordPayload(
                overview=payload.overview,
                vote_average=payload.vote_average,
                vote_count=payload.vote_count,
            )
        ],
        source=payload.source or PredictionSource.WEBAPP,
        file_name=payload.file_name,
    )


def _predict_batch(records: List[PredictionRecordPayload]) -> List[float]:
    cleaned = [clean_text(r.overview) for r in records]
    text_features = tfidf_vectorizer.transform(cleaned)
    numeric_features = pd.DataFrame(
        [[float(r.vote_average), float(r.vote_count)] for r in records],
        columns=["vote_average", "vote_count"],
    )
    combined_features = hstack([text_features, numeric_features.values])
    predictions = model.predict(combined_features)
    return [float(p) for p in predictions]


def _persist_predictions(batch: PredictionRequest, predictions: List[float], request_id: str) -> List[PredictionRecordResponse]:
    responses: List[PredictionRecordResponse] = []
    with session_scope() as session:
        for idx, (record, prediction) in enumerate(zip(batch.records, predictions)):
            db_row = PredictionRecord(
                request_id=request_id,
                source=batch.source.value,
                file_name=batch.file_name,
                record_index=idx,
                overview=record.overview,
                vote_average=float(record.vote_average),
                vote_count=int(record.vote_count),
                predicted_popularity=prediction,
            )
            session.add(db_row)
            responses.append(
                PredictionRecordResponse(
                    record_index=idx,
                    overview=record.overview,
                    vote_average=float(record.vote_average),
                    vote_count=int(record.vote_count),
                    predicted_popularity=prediction,
                )
            )
    return responses


def _summarise(predictions: List[float]) -> PredictionSummary:
    if not predictions:
        return PredictionSummary(count=0, mean_prediction=None, max_prediction=None, min_prediction=None)
    return PredictionSummary(
        count=len(predictions),
        mean_prediction=mean(predictions),
        max_prediction=max(predictions),
        min_prediction=min(predictions),
    )


def _parse_iso_datetime(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid datetime format: {value}") from exc


@app.get("/", tags=["General"])
def read_root():
    return {"status": "ok", "model_loaded": bool(model), "tfidf_loaded": bool(tfidf_vectorizer)}


@app.get("/healthz", tags=["General"])
def healthcheck():
    try:
        with session_scope() as session:
            session.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database unavailable: {exc}")
    return {"status": "healthy"}


@app.post("/predict", response_model=PredictionResponse, tags=["Prediction"])
def predict_popularity(payload: Union[PredictionRequest, LegacyPredictionRequest] = Body(...)):
    try:
        batch = _build_batch_request(payload)
        predictions = _predict_batch(batch.records)
        request_id = batch.request_id or uuid4().hex
        responses = _persist_predictions(batch, predictions, request_id)
        summary = _summarise(predictions)
        legacy_value = predictions[0] if predictions else None
        # Update response objects with DB timestamps
        with session_scope() as session:
            stored_rows = (
                session.query(PredictionRecord)
                .filter(PredictionRecord.request_id == request_id)
                .order_by(PredictionRecord.record_index.asc())
                .all()
            )
        for resp, stored in zip(responses, stored_rows):
            resp.prediction_time = stored.prediction_time.isoformat() if stored.prediction_time else None

        return PredictionResponse(
            request_id=request_id,
            source=batch.source,
            file_name=batch.file_name,
            predictions=responses,
            summary=summary,
            predicted_popularity=legacy_value,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/past-predictions", response_model=PastPredictionResponse, tags=["Prediction"])
def get_past_predictions(
    start_date: Optional[str] = Query(None, description="ISO start datetime"),
    end_date: Optional[str] = Query(None, description="ISO end datetime"),
    source: str = Query("all", description="Source filter: webapp|scheduled|api|all"),
    limit: int = Query(200, ge=1, le=1000),
):
    try:
        start_dt = _parse_iso_datetime(start_date)
        end_dt = _parse_iso_datetime(end_date)
        with session_scope() as session:
            query = session.query(PredictionRecord)
            if start_dt:
                query = query.filter(PredictionRecord.prediction_time >= start_dt)
            if end_dt:
                query = query.filter(PredictionRecord.prediction_time <= end_dt)
            if source != "all":
                query = query.filter(PredictionRecord.source == source)
            rows = (
                query.order_by(PredictionRecord.prediction_time.desc())
                .limit(limit)
                .all()
            )
        items = [
            PredictionRecordResponse(
                record_index=row.record_index,
                overview=row.overview,
                vote_average=row.vote_average,
                vote_count=row.vote_count,
                predicted_popularity=row.predicted_popularity,
                prediction_time=row.prediction_time.isoformat() if row.prediction_time else None,
            )
            for row in rows
        ]
        return PastPredictionResponse(items=items)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

