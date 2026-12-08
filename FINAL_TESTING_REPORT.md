# Final Testing & Production Readiness Report

**Project:** AI-Powered Placement Readiness Analyzer  
**Audit Date:** 2026-12-06  
**Database State:** Local PostgreSQL 16 (`127.0.0.1:5433`, database `placement`, Alembic revision `bf594d8b56dd`) preserved intact; all temporary test records cleaned up after test runs.

---

## 1. Features Verified (Checklist 1–20)

| # | Area | Verification Method & Result |
|---|---|---|
| 1 | **All 16 Frontend Pages** | Served via live `next build` + `next start` on `:3000`; all 16 routes (`/`, `/login`, `/register`, `/dashboard`, `/resume/upload`, `/resume/history`, `/jobs/new`, `/analysis`, `/skills`, `/interview`, `/interview/results`, `/interview/history`, `/readiness`, `/roadmap`, `/profile`, `/settings`) returned HTTP `200`. |
| 2 | **All FastAPI Endpoints** | Probed `/health`, `/api/v1/health`, `/api/v1/health/ready`, `/api/v1/meta`, `/api/v1/jobs/catalog`, `/docs`, `/api/v1/openapi.json` on live `uvicorn` (`:8000`) -> HTTP `200`, `database: "ok"`, `model_loaded: true`. Protected endpoints verified via `TestClient` integration tests. |
| 3 | **Auth & User-Level Authorization** | Verified `bcrypt` hashing, JWT auth, `401` on unauthenticated protected routes, `400`/`401` on invalid passwords, and `404` cross-user isolation on resumes, analyses, interviews, and roadmap tasks (`test_e2e_workflow.py`, `test_foundation.py`). |
| 4 | **PDF & DOCX Resume Uploads** | Tested HTTP multipart uploads for `.pdf` (`test_qa_audit.py`) and `.docx` (`test_e2e_workflow.py`), invalid magic-byte/extension rejection (`400`), oversized (`9 MB > 8 MB`) upload rejection (`400`), and blank-PDF OCR fallback handling without crashes. |
| 5 | **Resume Parsing & Profile Extraction** | Verified `PyMuPDF` and `python-docx` text extraction, contact/education/project/skill JSON parsing, and student review `PATCH /api/v1/resume/{id}/profile` (`test_ml_and_parsers.py`, `test_e2e_workflow.py`). |
| 6 | **Job Description Processing** | Tested `GET /api/v1/jobs/catalog` (Dataset B seeded roles) and `POST /api/v1/jobs` extraction of required/preferred skills, education, experience, and responsibilities. |
| 7 | **ATS Analysis (Real Resume & JD)** | Verified `POST /api/v1/analysis/analyze` persists `analyses` + `skill_gaps` + `readiness_scores` + `user_activity` in PostgreSQL and returns bounded `0–100` scores (`test_e2e_workflow.py`). |
| 8 | **`transparent_baseline` Scoring** | Verified `predict_compatibility()` selects `transparent_baseline` and scores well-matched resumes >25 points higher than mismatched resumes (`test_qa_audit.py`). |
| 9 | **Saved Random Forest Model Loading** | Verified `is_model_loaded() == True`, `backend/ml/saved_models/ats_model.pkl` loads `RandomForestRegressor` + `LinearRegression` + `TfidfVectorizer`, and `random_forest.predict()` executes cleanly (`test_qa_audit.py`). |
| 10 | **Matched, Partial & Missing Skills** | Verified alias normalization (`py`→`python`, `k8s`→`kubernetes`, `reactjs`→`react`) and related-cluster partial matching (`sql`↔`postgresql`, `react`↔`next.js`) (`test_ml_and_parsers.py`). |
| 11 | **Skill-Gap Recommendations** | Verified `GET /api/v1/skills/summary` and `GET /api/v1/skills/gaps` return matched/partial/missing counts, resume evidence, suggested topics, and recommended projects. |
| 12 | **Gemini Integration & Missing-Key Fallback** | Verified fallback activates cleanly when `GEMINI_API_KEY` is empty (`structured_fallback`, `browser_speech` WS status), and mocked `genai.Client` confirms `gemini` JSON parsing paths for questions, interview evaluation, and roadmaps (`test_qa_audit.py`). |
| 13 | **Mock Interview Workflow** | Verified consent enforcement (`voice` + `consent_audio=false` → `422`), `POST /api/v1/interview/start`, `POST /api/v1/interview/session` (follow-up generation), and `WS /api/v1/interview/live/{id}` (`test_e2e_workflow.py`, `test_qa_audit.py`). |
| 14 | **Interview Evaluation & Persistence** | Verified `POST /api/v1/interview/evaluate` persists per-question and overall 5-criterion rubric feedback (`technical_accuracy`, `relevance`, `completeness`, `communication_clarity`, `problem_solving`) and marks interviews `completed`. |
| 15 | **Placement Readiness Index (PRI)** | Verified weighted formula (`0.30` Resume + `0.30` Skills + `0.25` Interview + `0.15` Preparation), snapshot storage, and live score increase upon completing a roadmap task (`test_e2e_workflow.py`). |
| 16 | **Roadmap Generation & Task Completion** | Verified `POST /api/v1/roadmap/generate`, `GET /api/v1/roadmap`, and `PATCH /api/v1/roadmap/tasks/{id}` persistence in PostgreSQL. |
| 17 | **Dashboard Metrics from PostgreSQL** | Verified `GET /api/v1/dashboard` aggregates real readiness, latest analysis, skill overview, interview summary, roadmap progress, recent activity, and next steps from PostgreSQL. |
| 18 | **History & Profile Management** | Verified `GET /resume/history`, `GET /analysis/history`, `GET /interview/history`, `PATCH /auth/profile`, and `POST /auth/password` + re-login (`test_e2e_workflow.py`, `test_qa_audit.py`). |
| 19 | **Mobile Responsiveness** | Audited `app-shell.tsx`, `table.tsx`, `tabs.tsx`, `dialog.tsx`, and all 16 pages (`lg:pl-64`, mobile drawer, `overflow-x-auto` tables, responsive grids). Fixed missing mobile drawer scroll (`overflow-y-auto`) in `app-shell.tsx` and mobile tab-bar wrapping radius in `tabs.tsx`. |
| 20 | **Security & API Key Protection** | Scanned `frontend/` confirming zero occurrences of `GEMINI_API_KEY`, `JWT_SECRET`, or `DATABASE_URL`; verified `/api/v1/meta` leaks no secrets; added basename sanitization in `resume.py` against path-traversal filenames. |

---

## 2. Automated Test & Build Results

All commands below were executed directly after the final code fixes:

- **Backend Test Suite (`backend/.venv/Scripts/python.exe -m pytest -v`):**
  - **16 passed, 0 failed** in `34.76s`:
    - `tests/test_foundation.py` (7 tests)
    - `tests/test_ml_and_parsers.py` (5 tests)
    - `tests/test_e2e_workflow.py` (1 full end-to-end PostgreSQL workflow & isolation test)
    - `tests/test_qa_audit.py` (3 QA security, RF/baseline, PDF/OCR, password, Gemini & WebSocket tests)
- **Frontend Typecheck (`npx tsc --noEmit`):** Exit code `0` (0 errors).
- **Frontend Lint (`npm run lint`):** Exit code `0` (`No ESLint warnings or errors`).
- **Frontend Production Build (`npm run build`):** Exit code `0` (`Compiled successfully`, `Generating static pages (20/20)`).
- **Live Server Route Probe (`uvicorn` `:8000` + `next start` `:3000`):** All 7 tested FastAPI routes and all 16 frontend page routes returned HTTP `200`.

---

## 3. Bugs Discovered & Fixed During QA Audit

1. **PostgreSQL `WIN1252` JSONB UTF-8 Decode Crash:** Local `storage/pgdata` cluster was initialized with `WIN1252` encoding, causing an en-dash (`–`) inside `interview_feedback.suggestions` JSONB to raise `UnicodeDecodeError` in `psycopg`. Fixed by configuring `options="-c client_encoding=utf8"` in [session.py](file:///c:/Users/hp/OneDrive/Desktop/fourth_year_project/backend/database/session.py) and replacing the non-ASCII dash in [interview_service.py](file:///c:/Users/hp/OneDrive/Desktop/fourth_year_project/backend/services/interview_service.py).
2. **Path-Traversal Filename Storage:** Sanitized `original_filename` with `Path(...).name` in [resume.py](file:///c:/Users/hp/OneDrive/Desktop/fourth_year_project/backend/api/v1/endpoints/resume.py).
3. **Mobile Navigation Overflow & Tab Pill Wrapping:** Added `overflow-y-auto` to the mobile drawer nav container in [app-shell.tsx](file:///c:/Users/hp/OneDrive/Desktop/fourth_year_project/frontend/components/layout/app-shell.tsx) and changed `TabList` container radius to `rounded-2xl` in [tabs.tsx](file:///c:/Users/hp/OneDrive/Desktop/fourth_year_project/frontend/components/ui/tabs.tsx).

---

## 4. Gemini Configuration Status

- `.env` currently has `GEMINI_API_KEY=` empty.
- **Current behavior:** Interview question generation, follow-ups, 5-criterion rubric evaluation, learning roadmap generation, and voice/text interviews operate using structured deterministic fallbacks and browser Web Speech API (`SpeechRecognition` + `SpeechSynthesis`).
- **To enable live Gemini AI:** Set `GEMINI_API_KEY=<your-google-gemini-api-key>` in `.env` (server-side only) and restart the FastAPI backend. Live Gemini 2.5 Flash API calls and `WS /api/v1/interview/live/{interview_id}` were verified via unit mocks; live external Gemini API calls were not executed because no API key is present in `.env`.

---

## 5. ML Evaluation Results (`backend/ml/saved_models/model_metadata.json`)

- **Dataset:** Dataset A (`resume-ats-score-v1-en`, 6,247 cleaned rows after `<200`-char removal and deduplication).
- **Split:** Resume-grouped (`4,408` train / `924` validation / `915` test across `474` / `101` / `103` unique resumes) + Job-grouped unseen-job split (`4,655` train / `806` test across `48` unique test jobs).
- **Resume-Grouped Test Metrics:**
  - `RandomForestRegressor`: MAE = `20.9956`, RMSE = `24.2712`, R² = `0.0510`, Pearson r = `0.2551`
  - `LinearRegression`: MAE = `21.7321`, RMSE = `24.5787`, R² = `0.0268`, Pearson r = `0.1866`
- **Unseen-Job Test Metrics:**
  - `RandomForestRegressor`: MAE = `21.6869`, RMSE = `24.8461`, R² = `0.0541`, Pearson r = `0.2705`
  - `LinearRegression`: MAE = `22.1230`, RMSE = `24.6626`, R² = `0.0680`, Pearson r = `0.2990`
- **Production Method:** `transparent_baseline` (documented weighted sum of skill coverage, TF-IDF semantic similarity, project relevance, structure, education, and experience).

---

## 6. Deployment & Clean Environment Notes

- **Docker check:** `docker` / `docker compose` CLI is not installed on this Windows host, so container builds from [docker-compose.yml](file:///c:/Users/hp/OneDrive/Desktop/fourth_year_project/docker-compose.yml), [backend/Dockerfile](file:///c:/Users/hp/OneDrive/Desktop/fourth_year_project/backend/Dockerfile), and [frontend/Dockerfile](file:///c:/Users/hp/OneDrive/Desktop/fourth_year_project/frontend/Dockerfile) were not executed locally.
- **Local production setup verified:** Running PostgreSQL on `127.0.0.1:5433`, `uvicorn main:app --port 8000`, and `npm run start` (`next start --port 3000`) passed all endpoint and page checks.
- **Cloud deployment targets:**
  1. **PostgreSQL:** Neon or Supabase (`DATABASE_URL`).
  2. **FastAPI Backend:** Render using `backend/Dockerfile` or `alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port $PORT`.
  3. **Next.js Frontend:** Vercel (`frontend/` root directory, `NEXT_PUBLIC_API_URL` pointing to Render backend).

---

## 7. Known Limitations

1. **Compatibility Score Semantics:** Dataset A `ats_score` values are algorithmically generated similarity clusters (~25 / ~55 / ~85), not human recruiter labels; therefore the application uses `transparent_baseline` and presents scores strictly as compatibility estimates, not hiring probabilities.
2. **Offline Semantic Similarity Encoder:** `sentence-transformers` was not downloaded in this environment; TF-IDF cosine similarity is used as the documented semantic similarity feature.
3. **OCR System Binary:** `pytesseract` OCR fallback for scanned image-only PDFs gracefully handles missing system Tesseract binaries (`parse_status="ocr_unavailable"` unless `tesseract-ocr` is installed on the host/container; `backend/Dockerfile` includes `tesseract-ocr`).
4. **Live Gemini & Browser Mic Hardware:** End-to-end live Google Gemini API calls and physical browser microphone audio capture require a configured `GEMINI_API_KEY` and an interactive browser session with mic permissions.
