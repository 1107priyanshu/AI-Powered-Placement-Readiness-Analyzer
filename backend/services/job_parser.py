from __future__ import annotations

import json
import re
from functools import lru_cache

from services.skill_taxonomy import ROLES_PATH, display_skill, extract_skills_from_text, normalize_skill

EXP_RE = re.compile(r"(\d+(?:\.\d+)?(?:\s*[-–to]+\s*\d+(?:\.\d+)?)?\+?\s*(?:years?|yrs?)\s*(?:of\s+experience)?)", re.IGNORECASE)
EDU_RE = re.compile(
    r"([^\n.]*(?:bachelor|master|b\.?tech|b\.?e\.?|m\.?tech|computer science|degree|diploma|graduate)[^\n.]*)",
    re.IGNORECASE,
)

DEFAULT_PREDEFINED_ROLES = [
    {
        "title": "Software Engineer Intern",
        "category": "INFORMATION-TECHNOLOGY",
        "sample_description": (
            "Join our backend and platform engineering team to design, build, and test REST APIs in Python and FastAPI, "
            "write SQL queries for PostgreSQL databases, collaborate with React/TypeScript frontend engineers, and ship "
            "containerized services with Docker and Git. Strong foundation in Data Structures & Algorithms and Object-Oriented Programming required."
        ),
        "required_skills": ["Python", "SQL", "Git", "Data Structures & Algorithms", "REST API"],
        "education_requirements": "Pursuing Bachelor's degree in Computer Science or related engineering field",
        "experience_requirements": "0-1 years / internship or academic project experience",
    },
    {
        "title": "Full-Stack Developer",
        "category": "INFORMATION-TECHNOLOGY",
        "sample_description": (
            "Develop end-to-end web applications using React, Next.js, TypeScript, and Tailwind CSS on the frontend, "
            "backed by Node.js or Python FastAPI services and PostgreSQL. Implement authentication, automated testing, "
            "CI/CD pipelines, and deploy scalable services on AWS."
        ),
        "required_skills": ["React", "TypeScript", "Next.js", "PostgreSQL", "REST API", "Git"],
        "education_requirements": "B.Tech / B.E. / B.Sc in Computer Science or equivalent practical experience",
        "experience_requirements": "0-2 years",
    },
    {
        "title": "Data Analyst",
        "category": "INFORMATION-TECHNOLOGY",
        "sample_description": (
            "Analyze product and business datasets using SQL, Python, Pandas, and NumPy. Build executive dashboards in "
            "Power BI or Tableau, run statistical analyses, and communicate actionable findings to cross-functional stakeholders."
        ),
        "required_skills": ["SQL", "Python", "Pandas", "Data Analysis", "Statistics", "Power BI"],
        "education_requirements": "Bachelor's degree in Statistics, Mathematics, Computer Science, or Economics",
        "experience_requirements": "0-2 years",
    },
    {
        "title": "Machine Learning Engineer",
        "category": "INFORMATION-TECHNOLOGY",
        "sample_description": (
            "Build and evaluate machine learning pipelines in Python using Scikit-learn, Pandas, NumPy, and PyTorch or TensorFlow. "
            "Design reproducible preprocessing, feature engineering, NLP/text classification workflows, and deploy inference APIs with Docker."
        ),
        "required_skills": ["Python", "Machine Learning", "Scikit-learn", "Pandas", "NumPy", "Docker"],
        "education_requirements": "Bachelor's or Master's degree in Computer Science, Data Science, or AI/ML",
        "experience_requirements": "0-2 years",
    },
]


def parse_job_description(
    raw_text: str,
    explicit_required: list[str] | None = None,
    explicit_preferred: list[str] | None = None,
) -> dict:
    """Extract structured job requirements strictly from job description text and optional user-supplied skill lists."""
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]

    preferred_lines: list[str] = []
    required_lines: list[str] = []
    responsibility_lines: list[str] = []
    mode = "general"

    for line in lines:
        low = line.lower()
        if any(k in low for k in ("preferred", "nice to have", "bonus", "good to have", "plus")):
            mode = "preferred"
            preferred_lines.append(line)
            continue
        if any(k in low for k in ("required", "requirements", "must have", "qualifications", "skills")):
            mode = "required"
            required_lines.append(line)
            continue
        if any(k in low for k in ("responsibilities", "what you will do", "what you'll do", "duties", "role overview")):
            mode = "responsibilities"
            continue

        if mode == "preferred":
            preferred_lines.append(line)
        elif mode == "required":
            required_lines.append(line)
        elif mode == "responsibilities":
            cleaned = re.sub(r"^[•●▪\-\*\d.)\s]+", "", line).strip()
            if len(cleaned) >= 12:
                responsibility_lines.append(cleaned)

    all_extracted = extract_skills_from_text(raw_text)
    pref_extracted = extract_skills_from_text("\n".join(preferred_lines)) if preferred_lines else []

    req_set: list[str] = []
    for raw in (explicit_required or []):
        norm = normalize_skill(raw)
        if norm and norm not in req_set:
            req_set.append(norm)

    for skill in all_extracted:
        if skill not in pref_extracted and skill not in req_set:
            req_set.append(skill)

    pref_set: list[str] = []
    for raw in (explicit_preferred or []) + pref_extracted:
        norm = normalize_skill(raw)
        if norm and norm not in req_set and norm not in pref_set:
            pref_set.append(norm)

    exp_match = EXP_RE.search(raw_text)
    edu_match = EDU_RE.search(raw_text)

    if not responsibility_lines:
        responsibility_lines = [
            re.sub(r"^[•●▪\-\*\s]+", "", ln).strip()
            for ln in lines
            if ln.startswith(("-", "*", "•")) and len(ln) > 15
        ][:8]

    return {
        "required_skills": [display_skill(s) for s in req_set],
        "preferred_skills": [display_skill(s) for s in pref_set],
        "education_requirements": edu_match.group(1).strip() if edu_match else None,
        "experience_requirements": exp_match.group(1).strip() if exp_match else None,
        "responsibilities": responsibility_lines[:10],
    }


@lru_cache(maxsize=1)
def get_predefined_roles() -> list[dict]:
    """Return predefined roles seeded from Dataset B catalog plus curated placement roles."""
    roles = list(DEFAULT_PREDEFINED_ROLES)
    if ROLES_PATH.exists():
        try:
            data = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
            existing_titles = {r["title"].lower() for r in roles}
            for item in data.get("roles", []):
                title = str(item.get("title", "")).strip()
                if title and title.lower() not in existing_titles:
                    roles.append(item)
                    existing_titles.add(title.lower())
        except (OSError, ValueError):
            pass
    return roles
