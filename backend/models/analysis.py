from __future__ import annotations

from sqlalchemy import CheckConstraint, Float, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base
from models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

_SCORE = "({name} IS NULL OR ({name} >= 0 AND {name} <= 100))"


class Analysis(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One resume-to-job compatibility run. Score columns stay null until a real scorer writes them."""

    __tablename__ = "analyses"
    __table_args__ = (
        Index("ix_analyses_user_created", "user_id", "created_at"),
        CheckConstraint(_SCORE.format(name="compatibility_score"), name="ck_analyses_compatibility_score"),
        CheckConstraint(_SCORE.format(name="semantic_similarity"), name="ck_analyses_semantic_similarity"),
        CheckConstraint(_SCORE.format(name="skill_match_percent"), name="ck_analyses_skill_match_percent"),
        CheckConstraint(_SCORE.format(name="project_relevance"), name="ck_analyses_project_relevance"),
        CheckConstraint(_SCORE.format(name="structure_score"), name="ck_analyses_structure_score"),
        CheckConstraint(_SCORE.format(name="education_alignment"), name="ck_analyses_education_alignment"),
        CheckConstraint(_SCORE.format(name="experience_alignment"), name="ck_analyses_experience_alignment"),
    )

    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    resume_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False
    )
    job_description_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_descriptions.id", ondelete="CASCADE"), nullable=False
    )
    scoring_method: Mapped[str | None] = mapped_column(String(40))
    model_version: Mapped[str | None] = mapped_column(String(80))
    compatibility_score: Mapped[float | None] = mapped_column(Float)
    semantic_similarity: Mapped[float | None] = mapped_column(Float)
    skill_match_percent: Mapped[float | None] = mapped_column(Float)
    project_relevance: Mapped[float | None] = mapped_column(Float)
    structure_score: Mapped[float | None] = mapped_column(Float)
    education_alignment: Mapped[float | None] = mapped_column(Float)
    experience_alignment: Mapped[float | None] = mapped_column(Float)
    matched_skills: Mapped[list | None] = mapped_column(JSONB)
    partial_skills: Mapped[list | None] = mapped_column(JSONB)
    missing_skills: Mapped[list | None] = mapped_column(JSONB)
    recommendations: Mapped[list | None] = mapped_column(JSONB)
    notes: Mapped[str | None] = mapped_column(Text)

    user: Mapped[User] = relationship(back_populates="analyses")
    resume: Mapped[Resume] = relationship(back_populates="analyses")
    job_description: Mapped[JobDescription] = relationship(back_populates="analyses")
    skill_gaps: Mapped[list[SkillGap]] = relationship(back_populates="analysis", cascade="all, delete-orphan")
    readiness_scores: Mapped[list[ReadinessScore]] = relationship(back_populates="analysis")
    roadmaps: Mapped[list[LearningRoadmap]] = relationship(back_populates="analysis")


class SkillGap(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "skill_gaps"
    __table_args__ = (Index("ix_skill_gaps_analysis", "analysis_id"),)

    analysis_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    skill_name: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    priority: Mapped[str | None] = mapped_column(String(32))
    resume_evidence: Mapped[str | None] = mapped_column(Text)
    job_requirement: Mapped[str | None] = mapped_column(Text)

    analysis: Mapped[Analysis] = relationship(back_populates="skill_gaps")
