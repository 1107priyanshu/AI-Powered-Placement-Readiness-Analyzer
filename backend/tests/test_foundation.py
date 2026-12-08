from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_root_health_shape():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["phase"] == "production"
    assert body["database"] in {"ok", "unavailable"}
    assert isinstance(body["model_loaded"], bool)


def test_v1_meta_hides_secrets():
    response = client.get("/api/v1/meta")
    assert response.status_code == 200
    body = response.json()
    assert "scoring_note" in body
    assert "jwt" not in response.text.lower()
    assert "gemini_api_key" not in response.text.lower()
    assert "sk-" not in response.text


def test_cors_allows_frontend_origin():
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_register_validates_payload():
    invalid = client.post(
        "/api/v1/auth/register",
        json={"full_name": "A", "email": "not-an-email", "password": "short"},
    )
    assert invalid.status_code == 422


def test_protected_routes_require_auth():
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/dashboard").status_code == 401
    assert client.get("/api/v1/readiness").status_code == 401


def test_voice_interview_requires_consent():
    # Validation occurs even before/with auth or schema check
    from schemas.requests import InterviewCreate
    import pytest

    with pytest.raises(ValueError):
        InterviewCreate(interview_type="hr", mode="voice", consent_audio=False)


def test_models_register_expected_tables():
    from database.base import Base
    import models  # noqa: F401

    expected = {
        "users",
        "resumes",
        "resume_profiles",
        "job_descriptions",
        "skills",
        "resume_skills",
        "analyses",
        "skill_gaps",
        "interviews",
        "interview_questions",
        "interview_answers",
        "interview_feedback",
        "readiness_scores",
        "learning_roadmaps",
        "roadmap_tasks",
        "user_activity",
    }
    assert expected <= set(Base.metadata.tables)
