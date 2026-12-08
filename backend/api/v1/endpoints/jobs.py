from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.security import get_current_user
from database.session import get_db
from models.job import JobDescription
from models.user import User
from schemas.common import JobDescriptionRead, PredefinedRoleRead
from schemas.requests import JobCreate
from services.activity_service import log_activity
from services.job_parser import get_predefined_roles, parse_job_description

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/catalog", response_model=list[PredefinedRoleRead])
def list_predefined_roles() -> list[PredefinedRoleRead]:
    """Return predefined job roles seeded from Dataset B and curated placement tracks."""
    return [PredefinedRoleRead(**item) for item in get_predefined_roles()]


@router.post("", response_model=JobDescriptionRead, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobDescriptionRead:
    parsed = parse_job_description(
        payload.raw_text,
        explicit_required=payload.required_skills,
        explicit_preferred=payload.preferred_skills,
    )
    job = JobDescription(
        user_id=current_user.id,
        title=payload.title.strip(),
        company=payload.company.strip() if payload.company else None,
        raw_text=payload.raw_text.strip(),
        required_skills=parsed["required_skills"],
        preferred_skills=parsed["preferred_skills"],
        education_requirements=parsed["education_requirements"],
        experience_requirements=parsed["experience_requirements"],
        responsibilities=parsed["responsibilities"],
        source=payload.source,
    )
    db.add(job)
    db.flush()
    log_activity(
        db,
        current_user.id,
        "job_created",
        f"Saved target role: {job.title}",
        "job_description",
        job.id,
    )
    db.commit()
    db.refresh(job)
    return JobDescriptionRead.model_validate(job)


@router.get("", response_model=list[JobDescriptionRead])
def list_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[JobDescriptionRead]:
    rows = db.scalars(
        select(JobDescription)
        .where(JobDescription.user_id == current_user.id)
        .order_by(JobDescription.created_at.desc())
    ).all()
    return [JobDescriptionRead.model_validate(r) for r in rows]


@router.get("/{job_id}", response_model=JobDescriptionRead)
def get_job(
    job_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobDescriptionRead:
    job = db.get(JobDescription, job_id)
    if job is None or job.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
    return JobDescriptionRead.model_validate(job)
