from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.security import get_current_user
from database.session import get_db
from models.analysis import Analysis, SkillGap
from models.job import JobDescription
from models.user import User
from schemas.common import SkillGapRead, SkillsSummaryResponse
from services.readiness_service import suggest_learning_topics_and_projects

router = APIRouter(prefix="/skills", tags=["skills"])


def _resolve_analysis(db: Session, user_id: uuid.UUID, analysis_id: uuid.UUID | None) -> Analysis | None:
    if analysis_id is not None:
        row = db.get(Analysis, analysis_id)
        if row is None or row.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
        return row
    return db.scalar(select(Analysis).where(Analysis.user_id == user_id).order_by(Analysis.created_at.desc()))


@router.get("/gaps", response_model=list[SkillGapRead])
def list_skill_gaps(
    analysis_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SkillGapRead]:
    analysis = _resolve_analysis(db, current_user.id, analysis_id)
    if analysis is None:
        return []
    rows = db.scalars(
        select(SkillGap).where(SkillGap.analysis_id == analysis.id).order_by(SkillGap.status, SkillGap.skill_name)
    ).all()
    return [SkillGapRead.model_validate(r) for r in rows]


@router.get("/summary", response_model=SkillsSummaryResponse)
def skills_summary(
    analysis_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SkillsSummaryResponse:
    analysis = _resolve_analysis(db, current_user.id, analysis_id)
    if analysis is None:
        return SkillsSummaryResponse(
            suggested_topics=["Upload a resume and run an ATS analysis to view skill-specific topics."],
            recommended_projects=["Complete an ATS analysis against a target role to generate project recommendations."],
        )

    job = db.get(JobDescription, analysis.job_description_id)
    gaps = db.scalars(
        select(SkillGap).where(SkillGap.analysis_id == analysis.id).order_by(SkillGap.status, SkillGap.skill_name)
    ).all()

    matched = [g for g in gaps if g.status == "matched"]
    partial = [g for g in gaps if g.status == "partial"]
    missing = [g for g in gaps if g.status == "missing"]

    topics, projects = suggest_learning_topics_and_projects(
        [g.skill_name for g in missing],
        [g.skill_name for g in partial],
    )

    return SkillsSummaryResponse(
        analysis_id=analysis.id,
        job_title=job.title if job else None,
        coverage_percent=float(analysis.skill_match_percent or 0.0),
        matched_count=len(matched),
        partial_count=len(partial),
        missing_count=len(missing),
        gaps=[SkillGapRead.model_validate(g) for g in gaps],
        suggested_topics=topics,
        recommended_projects=projects,
    )
