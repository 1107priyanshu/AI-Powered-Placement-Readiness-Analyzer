from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.analysis import Analysis
from models.interview import Interview
from models.readiness import ReadinessScore
from models.roadmap import LearningRoadmap, RoadmapTask
from services.skill_taxonomy import display_skill

READINESS_WEIGHTS = {
    "resume": 0.30,
    "skill": 0.30,
    "interview": 0.25,
    "preparation": 0.15,
}
FORMULA_VERSION = "pri-v1.0"
READINESS_DISCLAIMER = (
    "Application-defined Placement Readiness Index (0.30 Resume + 0.30 Skills + 0.25 Interview + "
    "0.15 Preparation). This is a preparation indicator, not a guarantee of employment or hiring probability."
)


def compute_readiness_components(db: Session, user_id: uuid.UUID) -> tuple[float, float, float, float, uuid.UUID | None, uuid.UUID | None]:
    latest_analysis = db.scalar(
        select(Analysis).where(Analysis.user_id == user_id).order_by(Analysis.created_at.desc())
    )
    resume_comp = float(latest_analysis.compatibility_score or 0.0) if latest_analysis else 0.0
    skill_comp = float(latest_analysis.skill_match_percent or 0.0) if latest_analysis else 0.0

    evaluated_interviews = db.scalars(
        select(Interview)
        .where(Interview.user_id == user_id, Interview.overall_score.is_not(None))
        .order_by(Interview.created_at.desc())
    ).all()
    if evaluated_interviews:
        # Weight latest interview slightly higher while reflecting practice average
        latest_score = float(evaluated_interviews[0].overall_score or 0.0)
        avg_score = sum(float(i.overall_score or 0.0) for i in evaluated_interviews) / len(evaluated_interviews)
        interview_comp = round(0.6 * latest_score + 0.4 * avg_score, 2)
        latest_interview_id = evaluated_interviews[0].id
    else:
        interview_comp = 0.0
        latest_interview_id = None

    latest_roadmap = db.scalar(
        select(LearningRoadmap)
        .where(LearningRoadmap.user_id == user_id)
        .order_by(LearningRoadmap.created_at.desc())
    )
    if latest_roadmap:
        tasks = db.scalars(select(RoadmapTask).where(RoadmapTask.roadmap_id == latest_roadmap.id)).all()
        if tasks:
            done = sum(1 for t in tasks if t.completed)
            prep_comp = round((done / len(tasks)) * 100.0, 2)
        else:
            prep_comp = 0.0
    else:
        prep_comp = 0.0

    resume_comp = round(max(0.0, min(100.0, resume_comp)), 2)
    skill_comp = round(max(0.0, min(100.0, skill_comp)), 2)
    interview_comp = round(max(0.0, min(100.0, interview_comp)), 2)
    prep_comp = round(max(0.0, min(100.0, prep_comp)), 2)

    return (
        resume_comp,
        skill_comp,
        interview_comp,
        prep_comp,
        latest_analysis.id if latest_analysis else None,
        latest_interview_id,
    )


def recalculate_and_save_readiness(
    db: Session,
    user_id: uuid.UUID,
    analysis_id: uuid.UUID | None = None,
    interview_id: uuid.UUID | None = None,
) -> ReadinessScore:
    resume_comp, skill_comp, interview_comp, prep_comp, latest_aid, latest_iid = compute_readiness_components(
        db, user_id
    )
    index_value = round(
        READINESS_WEIGHTS["resume"] * resume_comp
        + READINESS_WEIGHTS["skill"] * skill_comp
        + READINESS_WEIGHTS["interview"] * interview_comp
        + READINESS_WEIGHTS["preparation"] * prep_comp,
        2,
    )
    row = ReadinessScore(
        user_id=user_id,
        analysis_id=analysis_id or latest_aid,
        interview_id=interview_id or latest_iid,
        resume_component=resume_comp,
        skill_component=skill_comp,
        interview_component=interview_comp,
        preparation_component=prep_comp,
        index_value=index_value,
        weights=READINESS_WEIGHTS,
        formula_version=FORMULA_VERSION,
    )
    db.add(row)
    return row


def suggest_learning_topics_and_projects(missing_skills: list[str], partial_skills: list[str]) -> tuple[list[str], list[str]]:
    topics: list[str] = []
    projects: list[str] = []
    for skill in missing_skills[:5]:
        s = display_skill(skill)
        topics.append(f"Core concepts, patterns, and common pitfalls in {s}")
        projects.append(f"Build a portfolio module integrating {s} with automated tests and README documentation")
    for skill in partial_skills[:3]:
        s = display_skill(skill)
        topics.append(f"Deepen production fluency in {s} and benchmark tradeoffs")
    if not topics:
        topics.append("System design fundamentals, behavioral storytelling (STAR), and timed coding drills")
    if not projects:
        projects.append("End-to-end capstone deployment with CI/CD, observability, and API documentation")
    return topics, projects
