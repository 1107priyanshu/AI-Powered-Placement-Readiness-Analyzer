import io

import docx
import pymupdf as fitz
import pytest

from ml.data_preprocessing import grouped_train_val_test_split, load_and_clean_dataset_a
from ml.feature_extraction import FEATURE_COLUMNS, extract_pair_features
from ml.predict import load_model_metadata, predict_compatibility
from services.job_parser import get_predefined_roles, parse_job_description
from services.resume_parser import extract_resume_text, parse_resume_structure, validate_resume_file
from services.skill_taxonomy import compare_skills, extract_skills_from_text, normalize_skill


def _make_sample_docx() -> bytes:
    doc = docx.Document()
    doc.add_paragraph("Asha Raman")
    doc.add_paragraph("asha.raman@example.com | +91 9876543210")
    doc.add_paragraph("Summary")
    doc.add_paragraph("Computer Science undergraduate building backend APIs and data tools.")
    doc.add_paragraph("Education")
    doc.add_paragraph("B.Tech in Computer Science, Example Institute of Technology, 2026, CGPA 8.7")
    doc.add_paragraph("Skills")
    doc.add_paragraph("Python, FastAPI, PostgreSQL, SQL, Docker, Git, React, TypeScript")
    doc.add_paragraph("Projects")
    doc.add_paragraph("Built an automated resume parser using PyMuPDF, Scikit-learn, and REST APIs.")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_sample_pdf() -> bytes:
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text(
        (50, 72),
        "Rohan Verma\nrohan.verma@example.com\nEducation\nB.E. Software Engineering 2026\n"
        "Skills\nPython, SQL, React, Docker, Kubernetes\nProjects\nBuilt a microservice gateway in Python.",
    )
    return pdf.tobytes()


def test_resume_validation_and_parsing_docx_and_pdf():
    docx_bytes = _make_sample_docx()
    assert validate_resume_file("resume.docx", None, docx_bytes) == ".docx"
    text, status = extract_resume_text(".docx", docx_bytes)
    assert status == "parsed"
    parsed = parse_resume_structure(text)
    assert parsed["email"] == "asha.raman@example.com"
    assert "python" in parsed["skills"]
    assert "postgresql" in parsed["skills"]
    assert len(parsed["education"]) >= 1
    assert len(parsed["projects"]) >= 1

    pdf_bytes = _make_sample_pdf()
    assert validate_resume_file("resume.pdf", "application/pdf", pdf_bytes) == ".pdf"
    pdf_text, pdf_status = extract_resume_text(".pdf", pdf_bytes)
    assert pdf_status == "parsed"
    assert "rohan.verma@example.com" in pdf_text

    with pytest.raises(ValueError):
        validate_resume_file("malware.exe", None, b"MZ\x90\x00")
    with pytest.raises(ValueError):
        validate_resume_file("fake.pdf", None, b"NOTAPDF")


def test_skill_normalization_and_comparison():
    assert normalize_skill("py") == "python"
    assert normalize_skill("k8s") == "kubernetes"
    assert normalize_skill("reactjs") == "react"
    extracted = extract_skills_from_text("Experience with py, k8s, postgres, and reactjs.")
    assert {"python", "kubernetes", "postgresql", "react"} <= set(extracted)

    cmp = compare_skills(
        resume_skills=["python", "sql", "react"],
        required_skills=["Python", "PostgreSQL", "Docker"],
        preferred_skills=["Next.js"],
    )
    assert "Python" in cmp["matched"]
    # SQL is related to PostgreSQL and React is related to Next.js -> partial matches
    assert "PostgreSQL" in cmp["partial"]
    assert "Next.js" in cmp["partial"]
    assert "Docker" in cmp["missing"]


def test_job_parser_and_catalog():
    roles = get_predefined_roles()
    assert len(roles) >= 4
    parsed = parse_job_description(
        "Required Skills: Python, FastAPI, PostgreSQL, 0-2 years experience, Bachelor's degree in CS.\n"
        "Preferred Skills: Docker, Kubernetes.\n"
        "Responsibilities:\n- Design REST APIs and automated tests."
    )
    assert "Python" in parsed["required_skills"]
    assert "Docker" in parsed["preferred_skills"]
    assert parsed["experience_requirements"] is not None


def test_dataset_a_grouped_split_has_zero_resume_leakage():
    df = load_and_clean_dataset_a()
    assert len(df) > 5000
    train_df, val_df, test_df = grouped_train_val_test_split(df, group_col="resume_group", random_state=42)
    train_groups = set(train_df["resume_group"])
    val_groups = set(val_df["resume_group"])
    test_groups = set(test_df["resume_group"])
    assert train_groups.isdisjoint(val_groups)
    assert train_groups.isdisjoint(test_groups)
    assert val_groups.isdisjoint(test_groups)


def test_feature_extraction_and_prediction_bounds():
    feats = extract_pair_features(
        resume_text="B.Tech CS. Skills: Python, FastAPI, SQL, Docker. Built REST APIs with automated tests.",
        job_text="Looking for a Python FastAPI backend developer with SQL and Docker experience.",
        semantic_similarity=62.5,
    )
    for col in FEATURE_COLUMNS:
        assert 0.0 <= feats[col] <= 100.0

    pred = predict_compatibility(
        resume_text="B.Tech CS. Skills: Python, FastAPI, SQL, Docker. Built REST APIs with automated tests.",
        job_text="Looking for a Python FastAPI backend developer with SQL and Docker experience.",
    )
    assert 0.0 <= pred["compatibility_score"] <= 100.0
    assert pred["scoring_method"] in {"random_forest", "transparent_baseline"}
    meta = load_model_metadata()
    assert meta is not None
    assert "random_forest" in meta and "linear_regression" in meta
