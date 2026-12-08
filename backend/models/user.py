from __future__ import annotations

from sqlalchemy import Boolean, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base
from models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (Index("ix_users_email", "email", unique=True),)

    email: Mapped[str] = mapped_column(String(320), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32))
    university: Mapped[str | None] = mapped_column(String(200))
    degree: Mapped[str | None] = mapped_column(String(200))
    graduation_year: Mapped[int | None] = mapped_column(Integer)
    headline: Mapped[str | None] = mapped_column(String(240))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")

    resumes: Mapped[list[Resume]] = relationship(back_populates="user", cascade="all, delete-orphan")
    resume_profiles: Mapped[list[ResumeProfile]] = relationship(back_populates="user")
    job_descriptions: Mapped[list[JobDescription]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    analyses: Mapped[list[Analysis]] = relationship(back_populates="user", cascade="all, delete-orphan")
    interviews: Mapped[list[Interview]] = relationship(back_populates="user", cascade="all, delete-orphan")
    readiness_scores: Mapped[list[ReadinessScore]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    learning_roadmaps: Mapped[list[LearningRoadmap]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    activities: Mapped[list[UserActivity]] = relationship(back_populates="user", cascade="all, delete-orphan")
