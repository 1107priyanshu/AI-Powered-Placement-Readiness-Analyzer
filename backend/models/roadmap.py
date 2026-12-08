from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base
from models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class LearningRoadmap(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "learning_roadmaps"
    __table_args__ = (Index("ix_learning_roadmaps_user_created", "user_id", "created_at"),)

    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    analysis_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("analyses.id", ondelete="SET NULL")
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    generated_by: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active", server_default="active")

    user: Mapped[User] = relationship(back_populates="learning_roadmaps")
    analysis: Mapped[Analysis | None] = relationship(back_populates="roadmaps")
    tasks: Mapped[list[RoadmapTask]] = relationship(back_populates="roadmap", cascade="all, delete-orphan")


class RoadmapTask(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "roadmap_tasks"
    __table_args__ = (Index("ix_roadmap_tasks_roadmap_week", "roadmap_id", "week_number", "sort_order"),)

    roadmap_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("learning_roadmaps.id", ondelete="CASCADE"), nullable=False
    )
    week_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    task_type: Mapped[str] = mapped_column(String(32), nullable=False)
    priority: Mapped[str] = mapped_column(String(32), nullable=False, default="medium", server_default="medium")
    estimated_hours: Mapped[float | None] = mapped_column(Float)
    completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")

    roadmap: Mapped[LearningRoadmap] = relationship(back_populates="tasks")
