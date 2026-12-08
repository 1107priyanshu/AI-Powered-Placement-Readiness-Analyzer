import base64
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from core.config import settings
from database.session import SessionLocal
from main import app
from models.user import User
from services.interview_service import (
    evaluate_interview_qa,
    generate_followup_question,
    generate_initial_questions,
    is_gemini_configured,
)
from services.roadmap_service import generate_learning_roadmap_plan

client = TestClient(app)


@pytest.mark.skipif(not is_gemini_configured(), reason="GEMINI_API_KEY not configured in environment")
def test_live_gemini_text_generation_evaluation_and_roadmap():
    # 1. Resume-based question generation
    res_qs = generate_initial_questions(
        interview_type="resume",
        role_title="Backend Python Engineer",
        skills=["Python", "FastAPI", "PostgreSQL", "Docker"],
        projects=["Built a distributed task scheduler with FastAPI and Redis"],
        required_skills=["Python", "FastAPI", "PostgreSQL"],
    )
    assert len(res_qs) >= 1
    assert all(q["source"] == "gemini" for q in res_qs)
    assert all(settings.gemini_api_key not in q["prompt"] for q in res_qs)

    # 2. Technical interview question generation
    tech_qs = generate_initial_questions(
        interview_type="technical",
        role_title="Backend Python Engineer",
        skills=["Python", "SQL", "Docker"],
        projects=[],
        required_skills=["Python", "PostgreSQL", "Docker"],
    )
    assert len(tech_qs) >= 1
    assert all(q["source"] == "gemini" for q in tech_qs)

    # 3. Follow-up generation
    followup_prompt, followup_src = generate_followup_question(
        interview_type="technical",
        question_prompt=tech_qs[0]["prompt"],
        answer_text="I used connection pooling in SQLAlchemy and added composite B-tree indexes on user_id and created_at to cut p95 query latency from 180ms to 14ms.",
        role_title="Backend Python Engineer",
    )
    assert followup_src == "gemini"
    assert len(followup_prompt) > 10

    # 4. Answer evaluation
    ev = evaluate_interview_qa(
        interview_type="technical",
        role_title="Backend Python Engineer",
        qa_pairs=[
            {
                "question_id": "q1",
                "prompt": tech_qs[0]["prompt"],
                "answer": "I used SQLAlchemy connection pooling and composite B-tree indexes on (user_id, created_at) so p95 latency dropped from 180ms to 14ms.",
            }
        ],
        target_skills=["Python", "PostgreSQL", "Docker"],
    )
    assert 0.0 <= ev["overall_score"] <= 100.0
    assert len(ev["per_question"]) == 1
    fb = ev["overall_feedback"]
    assert all(0.0 <= float(fb[k]) <= 100.0 for k in ("technical_accuracy", "relevance", "completeness", "communication_clarity", "problem_solving"))

    # 5. Personalized learning roadmap generation
    rm = generate_learning_roadmap_plan(
        role_title="Backend Python Engineer",
        missing_skills=["Docker", "Kubernetes"],
        partial_skills=["PostgreSQL"],
        focus="Containerization and query tuning",
        weeks=2,
    )
    assert rm["generated_by"] == "gemini"
    assert len(rm["tasks"]) >= 4


@pytest.mark.skipif(not is_gemini_configured(), reason="GEMINI_API_KEY not configured in environment")
def test_live_gemini_live_api_websocket_audio_and_security():
    email = f"gemlive_{uuid.uuid4().hex[:8]}@example.com"
    try:
        reg = client.post(
            "/api/v1/auth/register",
            json={"full_name": "Gemini Live Tester", "email": email, "password": "StrongPassword123!"},
        )
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        iv = client.post(
            "/api/v1/interview/start",
            headers=headers,
            json={"interview_type": "technical", "mode": "voice", "consent_audio": True},
        )
        assert iv.status_code == 201
        iv_data = iv.json()
        assert iv_data["gemini_configured"] is True
        iv_id = iv_data["interview"]["id"]

        # Reject invalid JWT on Live WS
        with client.websocket_connect(f"/api/v1/interview/live/{iv_id}?token=invalid-jwt") as bad_ws:
            err_msg = bad_ws.receive_json()
            assert err_msg["type"] == "error"

        # Real Gemini Live audio-to-audio session
        with client.websocket_connect(f"/api/v1/interview/live/{iv_id}?token={token}&modality=audio") as ws:
            status_msg = ws.receive_json()
            assert status_msg["type"] == "status"
            assert status_msg["gemini_live"] is True
            assert status_msg["modality"] == "audio"

            # Send 0.2s of 16kHz 16-bit PCM silence + text prompt to trigger AI voice reply
            silent_pcm = base64.b64encode(b"\x00\x00" * 3200).decode("ascii")
            ws.send_json({"type": "audio", "data": silent_pcm})
            ws.send_json({"type": "text", "text": "Hello, I am ready for my first technical question."})

            got_audio = False
            got_text = False
            for _ in range(40):
                frame = ws.receive_json()
                assert settings.gemini_api_key not in str(frame)
                if frame.get("type") == "ai_audio" and frame.get("data"):
                    got_audio = True
                    decoded = base64.b64decode(frame["data"])
                    assert len(decoded) > 0
                elif frame.get("type") == "ai_text" and frame.get("text"):
                    got_text = True
                elif frame.get("type") == "turn_complete":
                    break
            assert got_audio or got_text
            ws.send_json({"type": "close"})
    finally:
        with SessionLocal() as db:
            db.execute(delete(User).where(User.email == email))
            db.commit()
