from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.rate_limit import limiter
from core.security import get_current_user
from database.session import get_db
from ml.predict import predict_compatibility
from models.analysis import Analysis, SkillGap
from models.job import JobDescription
from models.resume import Resume
from models.skill import ResumeSkill, Skill
from models.user import User
from schemas.common import AnalysisDetailResponse, AnalysisRead, SkillGapRead
from schemas.requests import AnalysisCreate
from services.activity_service import log_activity
from services.readiness_service import recalculate_and_save_readiness

router = APIRouter(tags=["analysis"])

ANALYSIS_DISCLAIMER = (
    "Application-defined resume/job compatibility estimate derived from Dataset A similarity signals and "
    "extracted skill/structure features. This is not an employer ATS score and does not predict hiring probability."
)


def _to_detail(db: Session, analysis: Analysis) -> AnalysisDetailResponse:
    gaps = db.scalars(
        select(SkillGap).where(SkillGap.analysis_id == analysis.id).order_by(SkillGap.created_at)
    ).all()
    resume = db.get(Resume, analysis.resume_id)
    job = db.get(JobDescription, analysis.job_description_id)
    return AnalysisDetailResponse(
        analysis=AnalysisRead.model_validate(analysis),
        skill_gaps=[SkillGapRead.model_validate(g) for g in gaps],
        resume_filename=resume.original_filename if resume else None,
        job_title=job.title if job else None,
        disclaimer=ANALYSIS_DISCLAIMER,
    )


@router.post("/analysis/analyze", response_model=AnalysisDetailResponse, status_code=status.HTTP_201_CREATED)
@router.post("/analyses", response_model=AnalysisDetailResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
@limiter.limit("30/minute")
def run_analysis(
    request: Request,
    payload: AnalysisCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisDetailResponse:
    resume = db.get(Resume, payload.resume_id)
    if resume is None or resume.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    if not (resume.raw_text or "").strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resume has no extracted text to analyze. Upload a readable PDF or DOCX.",
        )

    job = db.get(JobDescription, payload.job_description_id)
    if job is None or job.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")

    resume_skills = db.scalars(
        select(Skill.name)
        .join(ResumeSkill, ResumeSkill.skill_id == Skill.id)
        .where(ResumeSkill.resume_id == resume.id)
    ).all()

    result = predict_compatibility(
        resume_text=resume.raw_text,
        job_text=job.raw_text,
        resume_skills=list(resume_skills),
        job_required_skills=list(job.required_skills or []),
        job_preferred_skills=list(job.preferred_skills or []),
    )

    analysis = Analysis(
        user_id=current_user.id,
        resume_id=resume.id,
        job_description_id=job.id,
        scoring_method=result["scoring_method"],
        model_version=result["model_version"],
        compatibility_score=result["compatibility_score"],
        semantic_similarity=result["semantic_similarity"],
        skill_match_percent=result["skill_match_percent"],
        project_relevance=result["project_relevance"],
        structure_score=result["structure_score"],
        education_alignment=result["education_alignment"],
        experience_alignment=result["experience_alignment"],
        matched_skills=result["matched_skills"],
        partial_skills=result["partial_skills"],
        missing_skills=result["missing_skills"],
        recommendations=result["recommendations"],
        notes=result["notes"],
    )
    db.add(analysis)
    db.flush()

    for gap in result["gap_items"]:
        db.add(
            SkillGap(
                analysis_id=analysis.id,
                user_id=current_user.id,
                skill_name=gap["skill_name"],
                status=gap["status"],
                priority=gap["priority"],
                resume_evidence=gap["resume_evidence"],
                job_requirement=gap["job_requirement"],
            )
        )

    db.flush()
    recalculate_and_save_readiness(db, current_user.id, analysis_id=analysis.id)
    log_activity(
        db,
        current_user.id,
        "analysis_completed",
        f"Analyzed {resume.original_filename} against {job.title} ({result['compatibility_score']}/100 via {result['scoring_method']})",
        "analysis",
        analysis.id,
    )
    db.commit()
    db.refresh(analysis)
    return _to_detail(db, analysis)


@router.get("/analysis/history", response_model=list[AnalysisDetailResponse])
def analysis_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AnalysisDetailResponse]:
    rows = db.scalars(
        select(Analysis).where(Analysis.user_id == current_user.id).order_by(Analysis.created_at.desc())
    ).all()
    return [_to_detail(db, row) for row in rows]


@router.get("/analysis/{analysis_id}", response_model=AnalysisDetailResponse)
def get_analysis(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisDetailResponse:
    row = db.get(Analysis, analysis_id)
    if row is None or row.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    return _to_detail(db, row)
