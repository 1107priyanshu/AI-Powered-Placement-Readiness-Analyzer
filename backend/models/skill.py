from __future__ import annotations

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base
from models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Skill(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "skills"
    __table_args__ = (Index("ix_skills_name", "name", unique=True),)

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str | None] = mapped_column(String(80))
    aliases: Mapped[list | None] = mapped_column(JSONB)

    resume_links: Mapped[list[ResumeSkill]] = relationship(back_populates="skill")


class ResumeSkill(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "resume_skills"
    __table_args__ = (
        UniqueConstraint("resume_id", "skill_id", name="uq_resume_skills_resume_skill"),
        Index("ix_resume_skills_resume", "resume_id"),
    )

    resume_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False
    )
    skill_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False
    )
    proficiency: Mapped[str | None] = mapped_column(String(32))
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="extracted", server_default="extracted")

    resume: Mapped[Resume] = relationship(back_populates="resume_skills")
    skill: Mapped[Skill] = relationship(back_populates="resume_links")
