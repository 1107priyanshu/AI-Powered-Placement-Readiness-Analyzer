from __future__ import annotations

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base
from models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Resume(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "resumes"
    __table_args__ = (Index("ix_resumes_user_created", "user_id", "created_at"),)

    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    original_filename: Mapped[str] = mapped_column(String(260), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(120), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    raw_text: Mapped[str | None] = mapped_column(Text)
    parse_status: Mapped[str] = mapped_column(String(32), nullable=False, default="stored", server_default="stored")

    user: Mapped[User] = relationship(back_populates="resumes")
    profile: Mapped[ResumeProfile | None] = relationship(
        back_populates="resume", cascade="all, delete-orphan", uselist=False
    )
    resume_skills: Mapped[list[ResumeSkill]] = relationship(
        back_populates="resume", cascade="all, delete-orphan"
    )
    analyses: Mapped[list[Analysis]] = relationship(back_populates="resume")
    interviews: Mapped[list[Interview]] = relationship(back_populates="resume")


class ResumeProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "resume_profiles"
    __table_args__ = (Index("ix_resume_profiles_resume", "resume_id", unique=True),)

    resume_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    full_name: Mapped[str | None] = mapped_column(String(200))
    email: Mapped[str | None] = mapped_column(String(320))
    phone: Mapped[str | None] = mapped_column(String(32))
    summary: Mapped[str | None] = mapped_column(Text)
    education: Mapped[list | None] = mapped_column(JSONB)
    experience: Mapped[list | None] = mapped_column(JSONB)
    projects: Mapped[list | None] = mapped_column(JSONB)
    certifications: Mapped[list | None] = mapped_column(JSONB)
    structured_profile: Mapped[dict | None] = mapped_column(JSONB)

    resume: Mapped[Resume] = relationship(back_populates="profile")
    user: Mapped[User] = relationship(back_populates="resume_profiles")
