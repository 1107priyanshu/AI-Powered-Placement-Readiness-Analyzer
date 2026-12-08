from __future__ import annotations

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base
from models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class JobDescription(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "job_descriptions"
    __table_args__ = (Index("ix_job_descriptions_user_created", "user_id", "created_at"),)

    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    company: Mapped[str | None] = mapped_column(String(200))
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    required_skills: Mapped[list | None] = mapped_column(JSONB)
    preferred_skills: Mapped[list | None] = mapped_column(JSONB)
    education_requirements: Mapped[str | None] = mapped_column(Text)
    experience_requirements: Mapped[str | None] = mapped_column(Text)
    responsibilities: Mapped[list | None] = mapped_column(JSONB)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="pasted", server_default="pasted")

    user: Mapped[User] = relationship(back_populates="job_descriptions")
    analyses: Mapped[list[Analysis]] = relationship(back_populates="job_description")
    interviews: Mapped[list[Interview]] = relationship(back_populates="job_description")
