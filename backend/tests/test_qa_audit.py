import json
import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import numpy as np
import pymupdf as fitz
from fastapi.testclient import TestClient
from sklearn.ensemble import RandomForestRegressor
from sqlalchemy import delete

from core.config import settings
from database.session import SessionLocal
from main import app
from ml.feature_extraction import FEATURE_COLUMNS
from ml.predict import is_model_loaded, load_model_bundle, load_model_metadata, predict_compatibility
from models.user import User
from services.interview_service import evaluate_interview_qa, generate_initial_questions, is_gemini_configured
from services.roadmap_service import generate_learning_roadmap_plan

client = TestClient(app)


def _pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    if text:
        page.insert_text((50, 72), text)
    return doc.tobytes()


def test_saved_random_forest_loads_and_transparent_baseline_orders_matches():
    assert is_model_loaded() is True
    bundle = load_model_bundle()
    assert bundle is not None
    assert isinstance(bundle["random_forest"], RandomForestRegressor)
    assert bundle["feature_columns"] == FEATURE_COLUMNS

    # Verify the saved Random Forest actually runs inference cleanly
    sample_row = np.array([[75.0, 80.0, 65.0, 70.0, 90.0, 85.0, 80.0, 25.0, 40.0]])
    rf_val = float(bundle["random_forest"].predict(sample_row)[0])
    assert 0.0 <= rf_val <= 100.0

    meta = load_model_metadata()
    assert meta is not None
    assert meta["production_method"] == "transparent_baseline"

    job_text = "Hiring Python FastAPI backend engineer with PostgreSQL, SQL, Docker, and REST API skills."
    strong_resume = (
        "B.Tech Computer Science. Email: a@b.com Phone: 9876543210. "
        "Skills: Python, FastAPI, PostgreSQL, SQL, Docker, REST API, Git. "
        "Projects: Built production FastAPI REST APIs with PostgreSQL and Docker."
    )
    weak_resume = (
        "Bachelor of Arts in History. Email: c@d.com Phone: 9876543210. "
        "Skills: MS Word, Event Planning. Experience: Organized campus cultural fests."
    )

    strong_pred = predict_compatibility(
        strong_resume,
        job_text,
        resume_skills=["Python", "FastAPI", "PostgreSQL", "SQL", "Docker", "REST API"],
        job_required_skills=["Python", "FastAPI", "PostgreSQL", "Docker", "REST API"],
    )
    weak_pred = predict_compatibility(
        weak_resume,
        job_text,
        resume_skills=[],
        job_required_skills=["Python", "FastAPI", "PostgreSQL", "Docker", "REST API"],
    )
    assert strong_pred["scoring_method"] == "transparent_baseline"
    assert strong_pred["compatibility_score"] > weak_pred["compatibility_score"] + 25.0


def test_gemini_integration_and_missing_key_fallback():
    # With empty key, fallback must activate cleanly
    with patch.object(settings, "gemini_api_key", ""):
        assert is_gemini_configured() is False
        qs = generate_initial_questions("technical", "Backend Developer", ["Python"], ["API"], ["Python", "SQL"])
        assert len(qs) >= 3
        assert all(q["source"] == "structured_fallback" for q in qs)

        rm = generate_learning_roadmap_plan("Backend Developer", ["Docker"], ["SQL"], weeks=2)
        assert rm["generated_by"] == "structured_fallback"
        assert len(rm["tasks"]) >= 4

    # With API key configured, Gemini client is invoked and JSON parsed
    fake_client = MagicMock()
    fake_client.models.generate_content.return_value = SimpleNamespace(
        text=json.dumps(
            {
                "questions": [{"category": "technical", "prompt": "Explain FastAPI dependency injection."}],
                "per_question": [
                    {
                        "question_id": "q1",
                        "technical_accuracy": 88,
                        "relevance": 90,
                        "completeness": 82,
                        "communication_clarity": 85,
                        "problem_solving": 84,
                        "comments": "Clear explanation.",
                        "strengths": ["Accurate terminology"],
                        "weaknesses": [],
                        "suggestions": ["Add benchmark numbers"],
                    }
                ],
                "overall_summary": {
                    "comments": "Strong session.",
                    "strengths": ["Clarity"],
                    "weaknesses": [],
                    "suggestions": [],
                },
                "title": "Gemini 2-Week Plan",
                "summary": "Focused backend plan",
                "tasks": [
                    {
                        "week_number": 1,
                        "title": "Build Dockerized FastAPI service",
                        "description": "Practice multi-stage builds",
                        "task_type": "project",
                        "priority": "high",
                        "estimated_hours": 4.0,
                    }
                ],
            }
        )
    )
    with (
        patch.object(settings, "gemini_api_key", "test-fake-key"),
        patch("services.interview_service.genai.Client", return_value=fake_client),
        patch("services.roadmap_service.genai.Client", return_value=fake_client),
    ):
        assert is_gemini_configured() is True
        g_qs = generate_initial_questions("technical", "Backend", ["Python"], [], ["Python"])
        assert g_qs[0]["source"] == "gemini"
        g_eval = evaluate_interview_qa("technical", "Backend", [{"question_id": "q1", "prompt": "P", "answer": "A"}], ["Python"])
        assert g_eval["overall_score"] > 80
        g_rm = generate_learning_roadmap_plan("Backend", ["Docker"], [], weeks=2)
        assert g_rm["generated_by"] == "gemini"


def test_pdf_upload_security_password_change_and_websocket():
    email = f"qa_{uuid.uuid4().hex[:8]}@example.com"
    old_pw = "InitialPass123!"
    new_pw = "UpdatedPass456!"

    try:
        reg = client.post("/api/v1/auth/register", json={"full_name": "QA Student", "email": email, "password": old_pw})
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Path traversal filename must be sanitized to basename
        pdf_data = _pdf_bytes(
            "QA Student\nqa@example.com\nEducation\nB.Tech CS 2026\n"
            "Skills\nPython, SQL, Docker, React\nProjects\nBuilt FastAPI REST service."
        )
        up = client.post(
            "/api/v1/resume/upload",
            headers=headers,
            files={"file": ("../../etc/qa_resume.pdf", pdf_data, "application/pdf")},
        )
        assert up.status_code == 201, up.text
        assert up.json()["resume"]["original_filename"] == "qa_resume.pdf"
        assert up.json()["resume"]["parse_status"] == "parsed"

        # Blank PDF triggers OCR fallback cleanly without 500
        blank_up = client.post(
            "/api/v1/resume/upload",
            headers=headers,
            files={"file": ("scanned.pdf", _pdf_bytes(""), "application/pdf")},
        )
        assert blank_up.status_code == 201
        assert blank_up.json()["resume"]["parse_status"] in {"empty_text", "ocr_unavailable", "parsed_ocr"}

        # Oversized upload (>8MB) rejected
        big_bytes = b"%PDF-1.4\n" + (b"0" * (9 * 1024 * 1024))
        big_up = client.post(
            "/api/v1/resume/upload",
            headers=headers,
            files={"file": ("huge.pdf", big_bytes, "application/pdf")},
        )
        assert big_up.status_code == 400

        # Voice interview + Live WebSocket auth & fallback status
        iv = client.post(
            "/api/v1/interview/start",
            headers=headers,
            json={"interview_type": "hr", "mode": "voice", "consent_audio": True},
        )
        assert iv.status_code == 201
        iv_id = iv.json()["interview"]["id"]
        assert iv.json()["live_ws_url"] == f"/api/v1/interview/live/{iv_id}"

        with patch.object(settings, "gemini_api_key", ""):
            with client.websocket_connect(f"/api/v1/interview/live/{iv_id}?token={token}") as ws:
                msg = ws.receive_json()
                assert msg["type"] == "status"
                assert msg["fallback"] == "browser_speech"
                ws.send_json({"type": "close"})

        # Password change & verify new password works
        bad_pw = client.post(
            "/api/v1/auth/password",
            headers=headers,
            json={"current_password": "WrongPassword123!", "new_password": new_pw},
        )
        assert bad_pw.status_code == 400

        ok_pw = client.post(
            "/api/v1/auth/password",
            headers=headers,
            json={"current_password": old_pw, "new_password": new_pw},
        )
        assert ok_pw.status_code == 200
        assert client.post("/api/v1/auth/login", json={"email": email, "password": new_pw}).status_code == 200
        assert client.post("/api/v1/auth/login", json={"email": email, "password": old_pw}).status_code == 401
    finally:
        with SessionLocal() as db:
            db.execute(delete(User).where(User.email == email))
            db.commit()
