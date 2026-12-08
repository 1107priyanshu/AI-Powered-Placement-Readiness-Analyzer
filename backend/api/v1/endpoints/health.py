from fastapi import APIRouter, Response, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from core.config import settings
from database.session import engine
from ml.predict import is_model_loaded, load_model_metadata
from schemas.common import HealthResponse, MetaResponse

router = APIRouter(tags=["health"])


def _database_status() -> str:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return "ok"
    except SQLAlchemyError:
        return "unavailable"


def health_payload() -> HealthResponse:
    database = _database_status()
    model_ok = is_model_loaded()
    return HealthResponse(
        status="ok" if database == "ok" else "degraded",
        service=settings.app_name,
        environment=settings.environment,
        database=database,
        model_loaded=model_ok,
        phase="production",
    )


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return health_payload()


@router.get("/health/ready", response_model=HealthResponse)
def ready(response: Response) -> HealthResponse:
    payload = health_payload()
    if payload.database != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return payload


@router.get("/meta", response_model=MetaResponse)
def meta() -> MetaResponse:
    model_ok = is_model_loaded()
    metadata = load_model_metadata() or {}
    method = metadata.get("production_method", "transparent_baseline")
    scoring_note = (
        f"Scoring method: {method}. Compatibility scores are application-defined estimates derived from "
        "Dataset A semantic similarity and extracted resume/job features, not an employer ATS or hiring guarantee."
    )
    return MetaResponse(
        service=settings.app_name,
        version="1.0.0",
        api_prefix=settings.api_v1_prefix,
        model_loaded=model_ok,
        scoring_note=scoring_note,
        max_upload_mb=settings.max_upload_mb,
    )
