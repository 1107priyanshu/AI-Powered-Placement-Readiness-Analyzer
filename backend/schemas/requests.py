import uuid
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    university: str | None = Field(default=None, max_length=200)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ProfileUpdate(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    phone: str | None = Field(default=None, max_length=32)
    university: str | None = Field(default=None, max_length=200)
    degree: str | None = Field(default=None, max_length=200)
    graduation_year: int | None = Field(default=None, ge=1980, le=2040)
    headline: str | None = Field(default=None, max_length=240)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class ResumeProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=200)
    email: str | None = Field(default=None, max_length=320)
    phone: str | None = Field(default=None, max_length=32)
    summary: str | None = Field(default=None, max_length=5000)
    education: list[str] | None = None
    experience: list[str] | None = None
    projects: list[str] | None = None
    certifications: list[str] | None = None
    skills: list[str] | None = None


class JobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    company: str | None = Field(default=None, max_length=200)
    raw_text: str = Field(min_length=40, max_length=20000)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    source: Literal["pasted", "predefined"] = "pasted"


class AnalysisCreate(BaseModel):
    resume_id: uuid.UUID
    job_description_id: uuid.UUID


class InterviewCreate(BaseModel):
    interview_type: Literal["hr", "technical", "resume", "job_specific"]
    mode: Literal["voice", "text"] = "text"
    consent_audio: bool = False
    job_description_id: uuid.UUID | None = None
    resume_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def voice_requires_consent(self) -> "InterviewCreate":
        if self.mode == "voice" and not self.consent_audio:
            raise ValueError("Audio consent is required before a voice session can start.")
        return self


class InterviewSessionTurn(BaseModel):
    interview_id: uuid.UUID
    question_id: uuid.UUID | None = None
    answer_text: str = Field(min_length=1, max_length=10000)
    duration_seconds: int | None = Field(default=None, ge=0, le=3600)
    audio_retained: bool = False
    request_followup: bool = True


class InterviewEvaluateRequest(BaseModel):
    interview_id: uuid.UUID


class RoadmapGenerate(BaseModel):
    analysis_id: uuid.UUID | None = None
    focus: str | None = Field(default=None, max_length=240)
    weeks: int = Field(default=4, ge=1, le=12)


class RoadmapTaskUpdate(BaseModel):
    completed: bool
