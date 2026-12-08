from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.security import get_current_user
from database.session import get_db
from models.readiness import ReadinessScore
from models.user import User
from schemas.common import ReadinessScoreRead, ReadinessSummaryResponse
from services.readiness_service import READINESS_DISCLAIMER, recalculate_and_save_readiness

router = APIRouter(prefix="/readiness", tags=["readiness"])


@router.get("", response_model=ReadinessSummaryResponse)
def get_readiness(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReadinessSummaryResponse:
    latest = db.scalar(
        select(ReadinessScore).where(ReadinessScore.user_id == current_user.id).order_by(ReadinessScore.created_at.desc())
    )
    if latest is None:
        latest = recalculate_and_save_readiness(db, current_user.id)
        db.commit()
        db.refresh(latest)

    history = db.scalars(
        select(ReadinessScore)
        .where(ReadinessScore.user_id == current_user.id)
        .order_by(ReadinessScore.created_at.asc())
        .limit(30)
    ).all()

    return ReadinessSummaryResponse(
        latest=ReadinessScoreRead.model_validate(latest),
        history=[ReadinessScoreRead.model_validate(h) for h in history],
        disclaimer=READINESS_DISCLAIMER,
    )


@router.get("/history", response_model=list[ReadinessScoreRead])
def get_readiness_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ReadinessScoreRead]:
    rows = db.scalars(
        select(ReadinessScore)
        .where(ReadinessScore.user_id == current_user.id)
        .order_by(ReadinessScore.created_at.asc())
        .limit(50)
    ).all()
    return [ReadinessScoreRead.model_validate(r) for r in rows]
