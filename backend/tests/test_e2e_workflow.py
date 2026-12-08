import io
import uuid

import docx
from fastapi.testclient import TestClient
from sqlalchemy import delete

from database.session import SessionLocal
from main import app
from models.user import User

client = TestClient(app)


def _docx_bytes() -> bytes:
    doc = docx.Document()
    doc.add_paragraph("Priya Nair")
    doc.add_paragraph("priya.nair@example.com | +91 9123456789")
    doc.add_paragraph("Education")
    doc.add_paragraph("B.Tech in Computer Science, 2026")
    doc.add_paragraph("Skills")
    doc.add_paragraph("Python, FastAPI, SQL, PostgreSQL, Git, React")
    doc.add_paragraph("Projects")
    doc.add_paragraph("Developed a REST API placement tracker using Python, FastAPI, and PostgreSQL.")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_complete_placement_workflow_and_user_isolation():
    email_a = f"student_a_{uuid.uuid4().hex[:8]}@example.com"
    email_b = f"student_b_{uuid.uuid4().hex[:8]}@example.com"
    password = "StrongPassword123!"

    try:
        # 1. Register & Login
        reg_a = client.post(
            "/api/v1/auth/register",
            json={"full_name": "Priya Nair", "email": email_a, "password": password, "university": "NIT Test"},
        )
        assert reg_a.status_code == 201, reg_a.text
        token_a = reg_a.json()["access_token"]
        headers_a = {"Authorization": f"Bearer {token_a}"}

        login_a = client.post("/api/v1/auth/login", json={"email": email_a, "password": password})
        assert login_a.status_code == 200
        assert client.get("/api/v1/auth/me", headers=headers_a).status_code == 200

        # Profile update
        prof_res = client.patch(
            "/api/v1/auth/profile",
            headers=headers_a,
            json={"full_name": "Priya Nair", "degree": "B.Tech CSE", "graduation_year": 2026},
        )
        assert prof_res.status_code == 200
        assert prof_res.json()["degree"] == "B.Tech CSE"

        # Register second user to verify strict record isolation
        reg_b = client.post(
            "/api/v1/auth/register",
            json={"full_name": "Other User", "email": email_b, "password": password},
        )
        assert reg_b.status_code == 201
        headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

        # 2. Resume Upload & Review
        upload_res = client.post(
            "/api/v1/resume/upload",
            headers=headers_a,
            files={
                "file": (
                    "priya_resume.docx",
                    _docx_bytes(),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )
        assert upload_res.status_code == 201, upload_res.text
        resume_id = upload_res.json()["resume"]["id"]
        assert "Python" in upload_res.json()["skills"]

        assert client.get(f"/api/v1/resume/{resume_id}", headers=headers_b).status_code == 404
        assert len(client.get("/api/v1/resume/history", headers=headers_a).json()) == 1

        patch_res = client.patch(
            f"/api/v1/resume/{resume_id}/profile",
            headers=headers_a,
            json={"full_name": "Priya Nair", "skills": ["Python", "FastAPI", "PostgreSQL", "React", "Git"]},
        )
        assert patch_res.status_code == 200

        # 3. Job Description & Catalog
        cat_res = client.get("/api/v1/jobs/catalog")
        assert cat_res.status_code == 200
        assert len(cat_res.json()) >= 4

        job_res = client.post(
            "/api/v1/jobs",
            headers=headers_a,
            json={
                "title": "Backend Engineer Intern",
                "company": "TestCorp",
                "raw_text": (
                    "We are hiring a Backend Engineer Intern with Python, FastAPI, PostgreSQL, Docker, and Kubernetes. "
                    "Responsibilities include building REST APIs and automated unit tests."
                ),
                "source": "pasted",
            },
        )
        assert job_res.status_code == 201, job_res.text
        job_id = job_res.json()["id"]

        # 4. ATS Analysis & Skill Gap
        ana_res = client.post(
            "/api/v1/analysis/analyze",
            headers=headers_a,
            json={"resume_id": resume_id, "job_description_id": job_id},
        )
        assert ana_res.status_code == 201, ana_res.text
        ana_body = ana_res.json()
        analysis_id = ana_body["analysis"]["id"]
        assert 0.0 <= ana_body["analysis"]["compatibility_score"] <= 100.0
        assert ana_body["analysis"]["scoring_method"] in {"random_forest", "transparent_baseline"}
        assert "Docker" in ana_body["analysis"]["missing_skills"]
        assert client.get(f"/api/v1/analysis/{analysis_id}", headers=headers_b).status_code == 404

        gaps_res = client.get(f"/api/v1/skills/summary?analysis_id={analysis_id}", headers=headers_a)
        assert gaps_res.status_code == 200
        assert gaps_res.json()["missing_count"] >= 1

        # 5. Mock Interview (consent check + start + turn + evaluate)
        no_consent = client.post(
            "/api/v1/interview/start",
            headers=headers_a,
            json={"interview_type": "technical", "mode": "voice", "consent_audio": False},
        )
        assert no_consent.status_code == 422

        iv_start = client.post(
            "/api/v1/interview/start",
            headers=headers_a,
            json={
                "interview_type": "technical",
                "mode": "text",
                "consent_audio": False,
                "job_description_id": job_id,
                "resume_id": resume_id,
            },
        )
        assert iv_start.status_code == 201, iv_start.text
        iv_id = iv_start.json()["interview"]["id"]
        first_q_id = iv_start.json()["questions"][0]["id"]

        turn_res = client.post(
            "/api/v1/interview/session",
            headers=headers_a,
            json={
                "interview_id": iv_id,
                "question_id": first_q_id,
                "answer_text": (
                    "I implemented FastAPI endpoints backed by PostgreSQL with indexed queries and pytest coverage "
                    "because latency increased under concurrent load; this reduced response times by 40%."
                ),
                "duration_seconds": 45,
                "request_followup": True,
            },
        )
        assert turn_res.status_code == 200
        assert turn_res.json()["followup_question"] is not None

        eval_res = client.post(
            "/api/v1/interview/evaluate",
            headers=headers_a,
            json={"interview_id": iv_id},
        )
        assert eval_res.status_code == 200
        assert eval_res.json()["interview"]["status"] == "completed"
        assert eval_res.json()["interview"]["overall_score"] > 0

        # 6. Learning Roadmap & Task Completion -> Readiness Index
        rm_res = client.post(
            "/api/v1/roadmap/generate",
            headers=headers_a,
            json={"analysis_id": analysis_id, "weeks": 2},
        )
        assert rm_res.status_code == 201
        tasks = rm_res.json()["tasks"]
        assert len(tasks) >= 4

        readiness_before = client.get("/api/v1/readiness", headers=headers_a).json()["latest"]
        assert readiness_before["preparation_component"] == 0.0

        patch_task = client.patch(
            f"/api/v1/roadmap/tasks/{tasks[0]['id']}",
            headers=headers_a,
            json={"completed": True},
        )
        assert patch_task.status_code == 200
        assert patch_task.json()["completed"] is True

        readiness_after = client.get("/api/v1/readiness", headers=headers_a).json()["latest"]
        assert readiness_after["preparation_component"] > 0.0
        assert readiness_after["index_value"] > readiness_before["index_value"]

        # 7. Dashboard aggregation
        dash_res = client.get("/api/v1/dashboard", headers=headers_a)
        assert dash_res.status_code == 200
        dash = dash_res.json()
        assert dash["latest_analysis"]["id"] == analysis_id
        assert dash["interview_summary"]["evaluated_sessions"] == 1
        assert dash["roadmap_progress"]["completed_tasks"] == 1
    finally:
        with SessionLocal() as db:
            db.execute(delete(User).where(User.email.in_([email_a, email_b])))
            db.commit()
