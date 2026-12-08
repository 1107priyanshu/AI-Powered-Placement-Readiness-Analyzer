"""Import every model so Alembic and SQLAlchemy see one metadata registry."""

from models.activity import UserActivity
from models.analysis import Analysis, SkillGap
from models.interview import Interview, InterviewAnswer, InterviewFeedback, InterviewQuestion
from models.job import JobDescription
from models.readiness import ReadinessScore
from models.resume import Resume, ResumeProfile
from models.roadmap import LearningRoadmap, RoadmapTask
from models.skill import ResumeSkill, Skill
from models.user import User

__all__ = [
    "Analysis",
    "Interview",
    "InterviewAnswer",
    "InterviewFeedback",
    "InterviewQuestion",
    "JobDescription",
    "LearningRoadmap",
    "ReadinessScore",
    "Resume",
    "ResumeProfile",
    "ResumeSkill",
    "RoadmapTask",
    "Skill",
    "SkillGap",
    "User",
    "UserActivity",
]
