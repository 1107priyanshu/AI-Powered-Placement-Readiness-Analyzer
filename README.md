# AI-Powered Placement Readiness Analyzer

Full-stack AI/ML placement preparation platform built with **Next.js (TypeScript, Tailwind CSS, Recharts)**, **FastAPI (SQLAlchemy, Alembic, JWT)**, **PostgreSQL**, **Scikit-learn**, and **Google Gemini API**.

> **Important Disclaimer:** Compatibility scores and the Placement Readiness Index are **application-defined estimates** derived from extracted resume/job features and Dataset A semantic similarity labels. They are **not** employer ATS scores and do **not** predict actual hiring or placement probability.

---

## Status

| Phase | State | Notes |
|---|---|---|
| 1. Dataset inspection | Done | See `backend/reports/dataset_inspection_report.md` |
| 2. Database schema & Alembic | Done | 16 PostgreSQL tables migrated (`bf594d8b56dd`) |
| 3. Auth, security & rate limiting | Done | bcrypt, JWT Bearer auth, SlowAPI rate limits, user-scoped access |
| 4. Resume & job parsing | Done | PyMuPDF + pytesseract OCR fallback, python-docx, structured JSON review, Dataset B role catalog |
| 5. ML pipeline & training | Done | Resume-grouped & job-grouped Dataset A evaluation; `backend/ml/saved_models/` |
| 6. ATS scoring & skill gaps | Done | Transparent scoring, alias taxonomy (312 seeded skills), partial/missing gaps |
| 7. Gemini AI mock interviews | Done | HR/Technical/Resume/Job-specific, voice UI + Gemini Live WS + fallback |
| 8. Readiness index & roadmaps | Done | PRI (0.30/0.30/0.25/0.15) + Gemini/structured weekly roadmap with task tracking |
| 9. Frontend-backend integration | Done | All 16 Next.js pages connected to live FastAPI endpoints |
| 10. Tests & deployment prep | Done | Automated unit/ML/E2E tests, Dockerfiles, deployment guide |

---

## Architecture & Key Modules

- `backend/main.py` — FastAPI app, CORS, SlowAPI rate limiting, OpenAPI docs (`/docs`).
- `backend/core/` — Configuration (`.env` loader), JWT + bcrypt auth (`security.py`), rate limiter (`rate_limit.py`).
- `backend/models/` — 16 SQLAlchemy ORM models (`users`, `resumes`, `resume_profiles`, `job_descriptions`, `skills`, `resume_skills`, `analyses`, `skill_gaps`, `interviews`, `interview_questions`, `interview_answers`, `interview_feedback`, `readiness_scores`, `learning_roadmaps`, `roadmap_tasks`, `user_activity`).
- `backend/services/` — Resume parser (PyMuPDF + OCR fallback + python-docx), job parser, skill taxonomy & alias matcher, Gemini/fallback interview & roadmap services, Placement Readiness calculator.
- `backend/ml/` — `seed_catalog.py`, `data_preprocessing.py`, `feature_extraction.py`, `train_model.py`, `evaluation.py`, `predict.py`, `saved_models/`.
- `frontend/app/` — 16 Next.js App Router pages with JWT AuthProvider, live microphone waveform, Recharts visualizations, and responsive studio layout.

---

## ML Pipeline & Honest Model Evaluation

Trained on **Dataset A** (`datasets/train.csv` + `datasets/validation.csv`, 6,247 cleaned rows after removing `<200`-char fragments and exact pair duplicates):

- **Leakage Controls:** Pooled and split strictly by `resume_group` (474 train / 101 val / 103 test unique resumes) so zero resumes cross splits. Also evaluated on a separate `job_group` split (48 unseen test jobs). `original_label` and `ats_score` are never used as features. TF-IDF is fit on training text only.
- **Resume-Grouped Test Metrics:**
  - `RandomForestRegressor`: MAE = `20.9956`, RMSE = `24.2712`, R² = `0.0510`, Pearson r = `0.2551`
  - `LinearRegression`: MAE = `21.7321`, RMSE = `24.5787`, R² = `0.0268`, Pearson r = `0.1866`
- **Production Selection:** Because `ats_score` values cluster around ~25 / ~55 / ~85 from an external embedding generator and surface text features generalize modestly (R² = `0.0510`), the pipeline selects **`transparent_baseline`** (weights: 30% skill match, 15% required skill coverage, 25% TF-IDF semantic similarity, 12% project relevance, 8% structure, 5% education, 5% experience) and reports `scoring_method` explicitly on every analysis.

---

## Local Development Setup

### 1. Environment Variables

Copy `.env.example` to `.env` (already present locally; never commit `.env`):

- `DATABASE_URL=postgresql+psycopg://placement:placement@127.0.0.1:5433/placement`
- `JWT_SECRET=<strong-random-secret>`
- `GEMINI_API_KEY=<your-google-gemini-api-key>` (optional for local testing: when empty, interview questions, evaluation, and roadmaps automatically use structured deterministic fallbacks; when set, Gemini 2.5 Flash + Gemini Live WebSocket activate on the server).

### 2. Start PostgreSQL

Using Docker:
```bash
docker compose up -d db
```
Or using the bundled embedded PostgreSQL runner:
```bash
node tools/dev-postgres.mjs
```

### 3. Backend Setup & Run

```bash
cd backend
.venv\Scripts\activate   # or: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python ml/seed_catalog.py
python ml/train_model.py
uvicorn main:app --reload --port 8000
```

### 4. Frontend Setup & Run

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

---

## Running Tests

```bash
# Backend unit, ML, parser, and end-to-end PostgreSQL integration tests
cd backend
pytest -v

# Frontend TypeScript, ESLint, and production build
cd frontend
npx tsc --noEmit
npm run lint
npm run build
```

---

## Deployment Guide

1. **PostgreSQL (Neon / Supabase):** Provision a managed PostgreSQL instance and set `DATABASE_URL` in Render environment variables.
2. **Backend (Render / Docker):** Deploy `backend/Dockerfile` (or `uvicorn main:app --host 0.0.0.0 --port $PORT`). Set `DATABASE_URL`, `JWT_SECRET`, `GEMINI_API_KEY`, and `BACKEND_CORS_ORIGINS=https://your-frontend.vercel.app`.
3. **Frontend (Vercel):** Deploy `frontend/` with root directory `frontend` and set `NEXT_PUBLIC_API_URL=https://your-backend.onrender.com`.
