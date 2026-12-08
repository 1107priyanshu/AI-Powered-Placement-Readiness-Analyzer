from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.security import get_current_user
from database.session import get_db
from models.activity import UserActivity
from models.analysis import Analysis
from models.interview import Interview
from models.readiness import ReadinessScore
from models.resume import Resume
from models.roadmap import LearningRoadmap, RoadmapTask
from models.user import User
from schemas.common import (
    ActivityRead,
    AnalysisRead,
    DashboardResponse,
    InterviewRead,
    ReadinessScoreRead,
    UserPublic,
)
from services.readiness_service import READINESS_DISCLAIMER, recalculate_and_save_readiness

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardResponse:
    latest_readiness = db.scalar(
        select(ReadinessScore).where(ReadinessScore.user_id == current_user.id).order_by(ReadinessScore.created_at.desc())
    )
    if latest_readiness is None:
        latest_readiness = recalculate_and_save_readiness(db, current_user.id)
        db.commit()
        db.refresh(latest_readiness)

    recent_analyses = db.scalars(
        select(Analysis).where(Analysis.user_id == current_user.id).order_by(Analysis.created_at.desc()).limit(5)
    ).all()
    latest_analysis = recent_analyses[0] if recent_analyses else None

    recent_interviews = db.scalars(
        select(Interview).where(Interview.user_id == current_user.id).order_by(Interview.created_at.desc()).limit(5)
    ).all()
    evaluated = [i for i in recent_interviews if i.overall_score is not None]
    avg_interview = round(sum(float(i.overall_score or 0.0) for i in evaluated) / len(evaluated), 2) if evaluated else 0.0

    latest_roadmap = db.scalar(
        select(LearningRoadmap).where(LearningRoadmap.user_id == current_user.id).order_by(LearningRoadmap.created_at.desc())
    )
    total_tasks = 0
    done_tasks = 0
    if latest_roadmap is not None:
        tasks = db.scalars(select(RoadmapTask).where(RoadmapTask.roadmap_id == latest_roadmap.id)).all()
        total_tasks = len(tasks)
        done_tasks = sum(1 for t in tasks if t.completed)

    activities = db.scalars(
        select(UserActivity).where(UserActivity.user_id == current_user.id).order_by(UserActivity.created_at.desc()).limit(8)
    ).all()

    resume_count = len(db.scalars(select(Resume.id).where(Resume.user_id == current_user.id)).all())

    next_steps: list[str] = []
    if resume_count == 0:
        next_steps.append("Upload a PDF or DOCX resume to extract your skills and structure.")
    if latest_analysis is None:
        next_steps.append("Save a target job description and run an ATS compatibility analysis.")
    elif latest_analysis.missing_skills:
        next_steps.append(f"Close top missing skills: {', '.join(latest_analysis.missing_skills[:3])}.")
    if not evaluated:
        next_steps.append("Complete a mock interview (voice or text) to unlock interview rubric scores.")
    if latest_roadmap is None:
        next_steps.append("Generate a personalized weekly learning roadmap from your skill gaps.")
    elif total_tasks > done_tasks:
        next_steps.append(f"Finish your next roadmap milestone ({done_tasks}/{total_tasks} completed).")

    return DashboardResponse(
        user=UserPublic.model_validate(current_user),
        readiness=ReadinessScoreRead.model_validate(latest_readiness),
        latest_analysis=AnalysisRead.model_validate(latest_analysis) if latest_analysis else None,
        skill_overview={
            "matched": len(latest_analysis.matched_skills or []) if latest_analysis else 0,
            "partial": len(latest_analysis.partial_skills or []) if latest_analysis else 0,
            "missing": len(latest_analysis.missing_skills or []) if latest_analysis else 0,
            "coverage_percent": float(latest_analysis.skill_match_percent or 0.0) if latest_analysis else 0.0,
        },
        interview_summary={
            "total_sessions": len(recent_interviews),
            "evaluated_sessions": len(evaluated),
            "average_score": avg_interview,
            "latest_score": float(evaluated[0].overall_score or 0.0) if evaluated else 0.0,
        },
        roadmap_progress={
            "has_roadmap": latest_roadmap is not None,
            "roadmap_title": latest_roadmap.title if latest_roadmap else None,
            "completed_tasks": done_tasks,
            "total_tasks": total_tasks,
            "percent": round((done_tasks / total_tasks) * 100.0, 2) if total_tasks else 0.0,
        },
        recent_activity=[ActivityRead.model_validate(a) for a in activities],
        recent_analyses=[AnalysisRead.model_validate(a) for a in recent_analyses],
        recent_interviews=[InterviewRead.model_validate(i) for i in recent_interviews],
        next_steps=next_steps,
        disclaimer=READINESS_DISCLAIMER,
    )
