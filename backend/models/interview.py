from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base
from models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

_SCORE = "({name} IS NULL OR ({name} >= 0 AND {name} <= 100))"


class Interview(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "interviews"
    __table_args__ = (
        Index("ix_interviews_user_created", "user_id", "created_at"),
        CheckConstraint(_SCORE.format(name="overall_score"), name="ck_interviews_overall_score"),
    )

    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    job_description_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_descriptions.id", ondelete="SET NULL")
    )
    resume_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("resumes.id", ondelete="SET NULL"))
    interview_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending", server_default="pending")
    mode: Mapped[str] = mapped_column(String(16), nullable=False, default="text", server_default="text")
    consent_audio: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    overall_score: Mapped[float | None] = mapped_column(Float)

    user: Mapped[User] = relationship(back_populates="interviews")
    job_description: Mapped[JobDescription | None] = relationship(back_populates="interviews")
    resume: Mapped[Resume | None] = relationship(back_populates="interviews")
    questions: Mapped[list[InterviewQuestion]] = relationship(
        back_populates="interview", cascade="all, delete-orphan"
    )
    feedback_items: Mapped[list[InterviewFeedback]] = relationship(
        back_populates="interview", cascade="all, delete-orphan"
    )
    readiness_scores: Mapped[list[ReadinessScore]] = relationship(back_populates="interview")


class InterviewQuestion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "interview_questions"
    __table_args__ = (Index("ix_interview_questions_interview_order", "interview_id", "order_index"),)

    interview_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False
    )
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="pending", server_default="pending")

    interview: Mapped[Interview] = relationship(back_populates="questions")
    answers: Mapped[list[InterviewAnswer]] = relationship(
        back_populates="question", cascade="all, delete-orphan"
    )
    feedback_items: Mapped[list[InterviewFeedback]] = relationship(back_populates="question")


class InterviewAnswer(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "interview_answers"
    __table_args__ = (Index("ix_interview_answers_question", "question_id"),)

    question_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("interview_questions.id", ondelete="CASCADE"), nullable=False
    )
    transcript: Mapped[str | None] = mapped_column(Text)
    audio_retained: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    duration_seconds: Mapped[int | None] = mapped_column(Integer)

    question: Mapped[InterviewQuestion] = relationship(back_populates="answers")


class InterviewFeedback(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "interview_feedback"
    __table_args__ = (
        Index("ix_interview_feedback_interview", "interview_id"),
        CheckConstraint(_SCORE.format(name="technical_accuracy"), name="ck_feedback_technical_accuracy"),
        CheckConstraint(_SCORE.format(name="relevance"), name="ck_feedback_relevance"),
        CheckConstraint(_SCORE.format(name="completeness"), name="ck_feedback_completeness"),
        CheckConstraint(_SCORE.format(name="communication_clarity"), name="ck_feedback_communication"),
        CheckConstraint(_SCORE.format(name="problem_solving"), name="ck_feedback_problem_solving"),
    )

    interview_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False
    )
    question_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("interview_questions.id", ondelete="CASCADE")
    )
    technical_accuracy: Mapped[float | None] = mapped_column(Float)
    relevance: Mapped[float | None] = mapped_column(Float)
    completeness: Mapped[float | None] = mapped_column(Float)
    communication_clarity: Mapped[float | None] = mapped_column(Float)
    problem_solving: Mapped[float | None] = mapped_column(Float)
    comments: Mapped[str | None] = mapped_column(Text)
    strengths: Mapped[list | None] = mapped_column(JSONB)
    weaknesses: Mapped[list | None] = mapped_column(JSONB)
    suggestions: Mapped[list | None] = mapped_column(JSONB)

    interview: Mapped[Interview] = relationship(back_populates="feedback_items")
    question: Mapped[InterviewQuestion | None] = relationship(back_populates="feedback_items")
