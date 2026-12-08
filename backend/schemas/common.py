import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Message(BaseModel):
    detail: str


class HealthResponse(BaseModel):
    status: str
    service: str
    environment: str
    database: str
    model_loaded: bool
    phase: str


class MetaResponse(BaseModel):
    service: str
    version: str
    api_prefix: str
    model_loaded: bool
    scoring_note: str
    max_upload_mb: int


class UserPublic(ORMModel):
    id: uuid.UUID
    email: str
    full_name: str
    phone: str | None = None
    university: str | None = None
    degree: str | None = None
    graduation_year: int | None = None
    headline: str | None = None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class ResumeRead(ORMModel):
    id: uuid.UUID
    user_id: uuid.UUID
    original_filename: str
    mime_type: str
    file_size_bytes: int
    parse_status: str
    raw_text: str | None = None
    created_at: datetime
    updated_at: datetime


class ResumeProfileRead(ORMModel):
    id: uuid.UUID
    resume_id: uuid.UUID
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    summary: str | None = None
    education: list | None = None
    experience: list | None = None
    projects: list | None = None
    certifications: list | None = None
    structured_profile: dict | None = None
    created_at: datetime


class ResumeDetailResponse(BaseModel):
    resume: ResumeRead
    profile: ResumeProfileRead | None = None
    skills: list[str] = Field(default_factory=list)


class JobDescriptionRead(ORMModel):
    id: uuid.UUID
    user_id: uuid.UUID
    title: str
    company: str | None = None
    raw_text: str
    required_skills: list | None = None
    preferred_skills: list | None = None
    education_requirements: str | None = None
    experience_requirements: str | None = None
    responsibilities: list | None = None
    source: str
    created_at: datetime


class PredefinedRoleRead(BaseModel):
    title: str
    category: str
    sample_description: str
    required_skills: list[str]
    education_requirements: str | None = None
    experience_requirements: str | None = None


class SkillRead(ORMModel):
    id: uuid.UUID
    name: str
    display_name: str
    category: str | None = None
    aliases: list | None = None


class ResumeSkillRead(ORMModel):
    id: uuid.UUID
    resume_id: uuid.UUID
    skill_id: uuid.UUID
    proficiency: str | None = None
    source: str


class AnalysisRead(ORMModel):
    id: uuid.UUID
    resume_id: uuid.UUID
    job_description_id: uuid.UUID
    scoring_method: str | None = None
    model_version: str | None = None
    compatibility_score: float | None = None
    semantic_similarity: float | None = None
    skill_match_percent: float | None = None
    project_relevance: float | None = None
    structure_score: float | None = None
    education_alignment: float | None = None
    experience_alignment: float | None = None
    matched_skills: list | None = None
    partial_skills: list | None = None
    missing_skills: list | None = None
    recommendations: list | None = None
    notes: str | None = None
    created_at: datetime


class SkillGapRead(ORMModel):
    id: uuid.UUID
    analysis_id: uuid.UUID
    skill_name: str
    status: str
    priority: str | None = None
    resume_evidence: str | None = None
    job_requirement: str | None = None


class AnalysisDetailResponse(BaseModel):
    analysis: AnalysisRead
    skill_gaps: list[SkillGapRead] = Field(default_factory=list)
    resume_filename: str | None = None
    job_title: str | None = None
    disclaimer: str


class SkillsSummaryResponse(BaseModel):
    analysis_id: uuid.UUID | None = None
    job_title: str | None = None
    coverage_percent: float = 0.0
    matched_count: int = 0
    partial_count: int = 0
    missing_count: int = 0
    gaps: list[SkillGapRead] = Field(default_factory=list)
    suggested_topics: list[str] = Field(default_factory=list)
    recommended_projects: list[str] = Field(default_factory=list)


class InterviewRead(ORMModel):
    id: uuid.UUID
    interview_type: str
    status: str
    mode: str
    consent_audio: bool
    job_description_id: uuid.UUID | None = None
    resume_id: uuid.UUID | None = None
    overall_score: float | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None
    created_at: datetime


class InterviewQuestionRead(ORMModel):
    id: uuid.UUID
    interview_id: uuid.UUID
    order_index: int
    category: str
    prompt: str
    source: str


class InterviewAnswerRead(ORMModel):
    id: uuid.UUID
    question_id: uuid.UUID
    transcript: str | None = None
    audio_retained: bool
    duration_seconds: int | None = None


class InterviewFeedbackRead(ORMModel):
    id: uuid.UUID
    interview_id: uuid.UUID
    question_id: uuid.UUID | None = None
    technical_accuracy: float | None = None
    relevance: float | None = None
    completeness: float | None = None
    communication_clarity: float | None = None
    problem_solving: float | None = None
    comments: str | None = None
    strengths: list | None = None
    weaknesses: list | None = None
    suggestions: list | None = None


class InterviewDetailResponse(BaseModel):
    interview: InterviewRead
    questions: list[InterviewQuestionRead] = Field(default_factory=list)
    answers: list[InterviewAnswerRead] = Field(default_factory=list)
    feedback: list[InterviewFeedbackRead] = Field(default_factory=list)
    gemini_configured: bool = False
    live_ws_url: str | None = None


class InterviewSessionTurnResponse(BaseModel):
    answer: InterviewAnswerRead
    followup_question: InterviewQuestionRead | None = None
    completed: bool = False


class ReadinessScoreRead(ORMModel):
    id: uuid.UUID
    resume_component: float
    skill_component: float
    interview_component: float
    preparation_component: float
    index_value: float
    weights: dict
    formula_version: str
    created_at: datetime


class ReadinessSummaryResponse(BaseModel):
    latest: ReadinessScoreRead
    history: list[ReadinessScoreRead] = Field(default_factory=list)
    disclaimer: str


class RoadmapTaskRead(ORMModel):
    id: uuid.UUID
    roadmap_id: uuid.UUID
    week_number: int
    title: str
    description: str | None = None
    task_type: str
    priority: str
    estimated_hours: float | None = None
    completed: bool
    completed_at: datetime | None = None
    sort_order: int


class LearningRoadmapRead(ORMModel):
    id: uuid.UUID
    title: str
    summary: str | None = None
    generated_by: str
    status: str
    created_at: datetime
    tasks: list[RoadmapTaskRead] = Field(default_factory=list)


class ActivityRead(ORMModel):
    id: uuid.UUID
    activity_type: str
    summary: str
    entity_type: str | None = None
    entity_id: uuid.UUID | None = None
    created_at: datetime


class DashboardResponse(BaseModel):
    user: UserPublic
    readiness: ReadinessScoreRead
    latest_analysis: AnalysisRead | None = None
    skill_overview: dict
    interview_summary: dict
    roadmap_progress: dict
    recent_activity: list[ActivityRead] = Field(default_factory=list)
    recent_analyses: list[AnalysisRead] = Field(default_factory=list)
    recent_interviews: list[InterviewRead] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
    disclaimer: str
