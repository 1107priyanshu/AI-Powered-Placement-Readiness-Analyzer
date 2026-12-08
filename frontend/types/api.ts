export type BackendHealth = {
  status: string;
  service: string;
  environment: string;
  database: string;
  model_loaded: boolean;
  phase: string;
};

export type BackendMeta = {
  service: string;
  version: string;
  api_prefix: string;
  model_loaded: boolean;
  scoring_note: string;
  max_upload_mb: number;
};

export type UserPublic = {
  id: string;
  email: string;
  full_name: string;
  phone?: string | null;
  university?: string | null;
  degree?: string | null;
  graduation_year?: number | null;
  headline?: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type AuthResponse = {
  access_token: string;
  token_type: string;
  user: UserPublic;
};

export type ResumeRead = {
  id: string;
  user_id: string;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  parse_status: string;
  raw_text?: string | null;
  created_at: string;
  updated_at: string;
};

export type ResumeProfileRead = {
  id: string;
  resume_id: string;
  full_name?: string | null;
  email?: string | null;
  phone?: string | null;
  summary?: string | null;
  education?: string[] | null;
  experience?: string[] | null;
  projects?: string[] | null;
  certifications?: string[] | null;
  structured_profile?: Record<string, unknown> | null;
  created_at: string;
};

export type ResumeDetailResponse = {
  resume: ResumeRead;
  profile: ResumeProfileRead | null;
  skills: string[];
};

export type JobDescriptionRead = {
  id: string;
  user_id: string;
  title: string;
  company?: string | null;
  raw_text: string;
  required_skills?: string[] | null;
  preferred_skills?: string[] | null;
  education_requirements?: string | null;
  experience_requirements?: string | null;
  responsibilities?: string[] | null;
  source: string;
  created_at: string;
};

export type PredefinedRoleRead = {
  title: string;
  category: string;
  sample_description: string;
  required_skills: string[];
  education_requirements?: string | null;
  experience_requirements?: string | null;
};

export type AnalysisRead = {
  id: string;
  resume_id: string;
  job_description_id: string;
  scoring_method?: string | null;
  model_version?: string | null;
  compatibility_score?: number | null;
  semantic_similarity?: number | null;
  skill_match_percent?: number | null;
  project_relevance?: number | null;
  structure_score?: number | null;
  education_alignment?: number | null;
  experience_alignment?: number | null;
  matched_skills?: string[] | null;
  partial_skills?: string[] | null;
  missing_skills?: string[] | null;
  recommendations?: string[] | null;
  notes?: string | null;
  created_at: string;
};

export type SkillGapRead = {
  id: string;
  analysis_id: string;
  skill_name: string;
  status: string;
  priority?: string | null;
  resume_evidence?: string | null;
  job_requirement?: string | null;
};

export type AnalysisDetailResponse = {
  analysis: AnalysisRead;
  skill_gaps: SkillGapRead[];
  resume_filename?: string | null;
  job_title?: string | null;
  disclaimer: string;
};

export type SkillsSummaryResponse = {
  analysis_id?: string | null;
  job_title?: string | null;
  coverage_percent: number;
  matched_count: number;
  partial_count: number;
  missing_count: number;
  gaps: SkillGapRead[];
  suggested_topics: string[];
  recommended_projects: string[];
};

export type InterviewRead = {
  id: string;
  interview_type: string;
  status: string;
  mode: string;
  consent_audio: boolean;
  job_description_id?: string | null;
  resume_id?: string | null;
  overall_score?: number | null;
  started_at?: string | null;
  ended_at?: string | null;
  created_at: string;
};

export type InterviewQuestionRead = {
  id: string;
  interview_id: string;
  order_index: number;
  category: string;
  prompt: string;
  source: string;
};

export type InterviewAnswerRead = {
  id: string;
  question_id: string;
  transcript?: string | null;
  audio_retained: boolean;
  duration_seconds?: number | null;
};

export type InterviewFeedbackRead = {
  id: string;
  interview_id: string;
  question_id?: string | null;
  technical_accuracy?: number | null;
  relevance?: number | null;
  completeness?: number | null;
  communication_clarity?: number | null;
  problem_solving?: number | null;
  comments?: string | null;
  strengths?: string[] | null;
  weaknesses?: string[] | null;
  suggestions?: string[] | null;
};

export type InterviewDetailResponse = {
  interview: InterviewRead;
  questions: InterviewQuestionRead[];
  answers: InterviewAnswerRead[];
  feedback: InterviewFeedbackRead[];
  gemini_configured: boolean;
  live_ws_url?: string | null;
};

export type InterviewSessionTurnResponse = {
  answer: InterviewAnswerRead;
  followup_question: InterviewQuestionRead | null;
  completed: boolean;
};

export type ReadinessScoreRead = {
  id: string;
  resume_component: number;
  skill_component: number;
  interview_component: number;
  preparation_component: number;
  index_value: number;
  weights: Record<string, number>;
  formula_version: string;
  created_at: string;
};

export type ReadinessSummaryResponse = {
  latest: ReadinessScoreRead;
  history: ReadinessScoreRead[];
  disclaimer: string;
};

export type RoadmapTaskRead = {
  id: string;
  roadmap_id: string;
  week_number: number;
  title: string;
  description?: string | null;
  task_type: string;
  priority: string;
  estimated_hours?: number | null;
  completed: boolean;
  completed_at?: string | null;
  sort_order: number;
};

export type LearningRoadmapRead = {
  id: string;
  title: string;
  summary?: string | null;
  generated_by: string;
  status: string;
  created_at: string;
  tasks: RoadmapTaskRead[];
};

export type ActivityRead = {
  id: string;
  activity_type: string;
  summary: string;
  entity_type?: string | null;
  entity_id?: string | null;
  created_at: string;
};

export type DashboardResponse = {
  user: UserPublic;
  readiness: ReadinessScoreRead;
  latest_analysis: AnalysisRead | null;
  skill_overview: {
    matched: number;
    partial: number;
    missing: number;
    coverage_percent: number;
  };
  interview_summary: {
    total_sessions: number;
    evaluated_sessions: number;
    average_score: number;
    latest_score: number;
  };
  roadmap_progress: {
    has_roadmap: boolean;
    roadmap_title?: string | null;
    completed_tasks: number;
    total_tasks: number;
    percent: number;
  };
  recent_activity: ActivityRead[];
  recent_analyses: AnalysisRead[];
  recent_interviews: InterviewRead[];
  next_steps: string[];
  disclaimer: string;
};
