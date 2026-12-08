from __future__ import annotations

from sqlalchemy import CheckConstraint, Float, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base
from models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class ReadinessScore(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Application-defined placement readiness index. Not a hiring probability."""

    __tablename__ = "readiness_scores"
    __table_args__ = (
        Index("ix_readiness_scores_user_created", "user_id", "created_at"),
        CheckConstraint("resume_component >= 0 AND resume_component <= 100", name="ck_readiness_resume"),
        CheckConstraint("skill_component >= 0 AND skill_component <= 100", name="ck_readiness_skill"),
        CheckConstraint("interview_component >= 0 AND interview_component <= 100", name="ck_readiness_interview"),
        CheckConstraint("preparation_component >= 0 AND preparation_component <= 100", name="ck_readiness_preparation"),
        CheckConstraint("index_value >= 0 AND index_value <= 100", name="ck_readiness_index"),
    )

    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    analysis_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("analyses.id", ondelete="SET NULL")
    )
    interview_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("interviews.id", ondelete="SET NULL")
    )
    resume_component: Mapped[float] = mapped_column(Float, nullable=False)
    skill_component: Mapped[float] = mapped_column(Float, nullable=False)
    interview_component: Mapped[float] = mapped_column(Float, nullable=False)
    preparation_component: Mapped[float] = mapped_column(Float, nullable=False)
    index_value: Mapped[float] = mapped_column(Float, nullable=False)
    weights: Mapped[dict] = mapped_column(JSONB, nullable=False)
    formula_version: Mapped[str] = mapped_column(String(40), nullable=False)

    user: Mapped[User] = relationship(back_populates="readiness_scores")
    analysis: Mapped[Analysis | None] = relationship(back_populates="readiness_scores")
    interview: Mapped[Interview | None] = relationship(back_populates="readiness_scores")
