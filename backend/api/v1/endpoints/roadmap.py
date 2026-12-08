from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.rate_limit import limiter
from core.security import get_current_user
from database.session import get_db
from models.analysis import Analysis
from models.job import JobDescription
from models.roadmap import LearningRoadmap, RoadmapTask
from models.user import User
from schemas.common import LearningRoadmapRead, RoadmapTaskRead
from schemas.requests import RoadmapGenerate, RoadmapTaskUpdate
from services.activity_service import log_activity
from services.readiness_service import recalculate_and_save_readiness
from services.roadmap_service import generate_learning_roadmap_plan

router = APIRouter(tags=["roadmap"])


def _load_roadmap_read(db: Session, roadmap: LearningRoadmap) -> LearningRoadmapRead:
    tasks = db.scalars(
        select(RoadmapTask)
        .where(RoadmapTask.roadmap_id == roadmap.id)
        .order_by(RoadmapTask.week_number, RoadmapTask.sort_order)
    ).all()
    return LearningRoadmapRead(
        id=roadmap.id,
        title=roadmap.title,
        summary=roadmap.summary,
        generated_by=roadmap.generated_by,
        status=roadmap.status,
        created_at=roadmap.created_at,
        tasks=[RoadmapTaskRead.model_validate(t) for t in tasks],
    )


@router.post("/roadmap/generate", response_model=LearningRoadmapRead, status_code=status.HTTP_201_CREATED)
@router.post("/roadmaps", response_model=LearningRoadmapRead, status_code=status.HTTP_201_CREATED, include_in_schema=False)
@limiter.limit("15/minute")
def generate_roadmap(
    request: Request,
    payload: RoadmapGenerate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningRoadmapRead:
    analysis: Analysis | None = None
    if payload.analysis_id is not None:
        analysis = db.get(Analysis, payload.analysis_id)
        if analysis is None or analysis.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    else:
        analysis = db.scalar(
            select(Analysis).where(Analysis.user_id == current_user.id).order_by(Analysis.created_at.desc())
        )

    role_title = payload.focus or "Software Engineer"
    missing_skills: list[str] = []
    partial_skills: list[str] = []
    if analysis is not None:
        job = db.get(JobDescription, analysis.job_description_id)
        if job is not None and not payload.focus:
            role_title = job.title
        missing_skills = list(analysis.missing_skills or [])
        partial_skills = list(analysis.partial_skills or [])

    plan = generate_learning_roadmap_plan(
        role_title=role_title,
        missing_skills=missing_skills,
        partial_skills=partial_skills,
        focus=payload.focus,
        weeks=payload.weeks,
    )

    roadmap = LearningRoadmap(
        user_id=current_user.id,
        analysis_id=analysis.id if analysis else None,
        title=plan["title"],
        summary=plan["summary"],
        generated_by=plan["generated_by"],
        status="active",
    )
    db.add(roadmap)
    db.flush()

    for task_data in plan["tasks"]:
        db.add(
            RoadmapTask(
                roadmap_id=roadmap.id,
                week_number=task_data["week_number"],
                title=task_data["title"],
                description=task_data.get("description"),
                task_type=task_data["task_type"],
                priority=task_data["priority"],
                estimated_hours=task_data.get("estimated_hours"),
                completed=False,
                sort_order=task_data["sort_order"],
            )
        )

    db.flush()
    recalculate_and_save_readiness(db, current_user.id)
    log_activity(
        db,
        current_user.id,
        "roadmap_generated",
        f"Generated {roadmap.title} ({roadmap.generated_by})",
        "learning_roadmap",
        roadmap.id,
    )
    db.commit()
    db.refresh(roadmap)
    return _load_roadmap_read(db, roadmap)


@router.get("/roadmap", response_model=LearningRoadmapRead | None)
def get_latest_roadmap(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningRoadmapRead | None:
    roadmap = db.scalar(
        select(LearningRoadmap)
        .where(LearningRoadmap.user_id == current_user.id)
        .order_by(LearningRoadmap.created_at.desc())
    )
    if roadmap is None:
        return None
    return _load_roadmap_read(db, roadmap)


@router.patch("/roadmap/tasks/{task_id}", response_model=RoadmapTaskRead)
def toggle_roadmap_task(
    task_id: uuid.UUID,
    payload: RoadmapTaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoadmapTaskRead:
    task = db.get(RoadmapTask, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap task not found.")
    roadmap = db.get(LearningRoadmap, task.roadmap_id)
    if roadmap is None or roadmap.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap task not found.")

    task.completed = payload.completed
    task.completed_at = datetime.now(timezone.utc) if payload.completed else None
    db.flush()
    recalculate_and_save_readiness(db, current_user.id)
    log_activity(
        db,
        current_user.id,
        "roadmap_task_updated",
        f"{'Completed' if payload.completed else 'Reopened'} roadmap task: {task.title}",
        "roadmap_task",
        task.id,
    )
    db.commit()
    db.refresh(task)
    return RoadmapTaskRead.model_validate(task)
