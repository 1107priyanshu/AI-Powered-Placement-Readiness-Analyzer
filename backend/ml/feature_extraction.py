from __future__ import annotations

import re
from typing import Iterable

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import paired_cosine_distances

from services.skill_taxonomy import compare_skills, extract_skills_from_text

FEATURE_COLUMNS = [
    "skill_match_percent",
    "required_skill_coverage",
    "semantic_similarity",
    "project_relevance",
    "structure_score",
    "education_alignment",
    "experience_alignment",
    "token_jaccard",
    "length_ratio",
]

DEGREE_LEVELS = [
    ("phd", 4),
    ("doctorate", 4),
    ("master", 3),
    ("m.tech", 3),
    ("m.sc", 3),
    ("mca", 3),
    ("mba", 3),
    ("bachelor", 2),
    ("b.tech", 2),
    ("b.e", 2),
    ("b.sc", 2),
    ("bca", 2),
    ("diploma", 1),
]

YEARS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)", re.IGNORECASE)
PROJECT_HEADER_RE = re.compile(r"(?:projects?|academic projects?|personal projects?)[:\s\n]+(.{40,1200})", re.IGNORECASE | re.DOTALL)
ACTION_VERBS = {
    "built",
    "developed",
    "designed",
    "implemented",
    "deployed",
    "architected",
    "optimized",
    "engineered",
    "automated",
    "analyzed",
    "created",
    "led",
}


def fit_tfidf_vectorizer(train_resumes: Iterable[str], train_jobs: Iterable[str]) -> TfidfVectorizer:
    """Fit TF-IDF strictly on training texts to prevent leakage."""
    corpus = list(train_resumes) + list(train_jobs)
    vectorizer = TfidfVectorizer(
        max_features=8000,
        ngram_range=(1, 2),
        stop_words="english",
        sublinear_tf=True,
        min_df=2,
    )
    vectorizer.fit(corpus)
    return vectorizer


def compute_semantic_similarity_batch(
    vectorizer: TfidfVectorizer,
    resumes: list[str],
    jobs: list[str],
) -> np.ndarray:
    """Return 0-100 TF-IDF cosine similarity for paired (resume, job) lists."""
    res_mat = vectorizer.transform(resumes)
    job_mat = vectorizer.transform(jobs)
    # paired_cosine_distances returns 1 - cosine_similarity
    sims = 1.0 - paired_cosine_distances(res_mat, job_mat)
    sims = np.clip(sims * 100.0, 0.0, 100.0)
    return np.round(sims, 2)


def _tokenize_words(text: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]{1,}", text.lower()))


def _max_degree_level(text: str) -> int:
    low = text.lower()
    best = 0
    for kw, level in DEGREE_LEVELS:
        if kw in low:
            best = max(best, level)
    return best


def _max_years(text: str) -> float:
    matches = [float(m.group(1)) for m in YEARS_RE.finditer(text)]
    if not matches:
        return 0.0
    # Cap noisy outliers at 15 years per dataset inspection report
    return min(15.0, max(matches))


def compute_structure_score(resume_text: str) -> float:
    """Evaluate structural completeness of a resume (0-100)."""
    low = resume_text.lower()
    score = 0.0
    if "@" in resume_text or "email" in low:
        score += 15.0
    if re.search(r"\d{7,}", resume_text):
        score += 10.0
    if any(k in low for k in ("education", "university", "college", "b.tech", "bachelor", "degree")):
        score += 20.0
    if any(k in low for k in ("skills", "technologies", "tools", "programming")):
        score += 20.0
    if any(k in low for k in ("experience", "internship", "employment", "work history")):
        score += 15.0
    if any(k in low for k in ("project", "projects", "github")):
        score += 10.0
    word_count = len(resume_text.split())
    if 180 <= word_count <= 1400:
        score += 10.0
    elif word_count >= 80:
        score += 5.0
    return round(min(100.0, score), 2)


def compute_project_relevance(resume_text: str, job_text: str, resume_skills: list[str], job_skills: list[str]) -> float:
    """Estimate how relevant the candidate's projects/hands-on work are to the target job (0-100)."""
    match = PROJECT_HEADER_RE.search(resume_text)
    project_segment = match.group(1) if match else resume_text[:2000]
    proj_tokens = _tokenize_words(project_segment)
    job_tokens = _tokenize_words(job_text)
    if not job_tokens:
        return 50.0

    overlap = len(proj_tokens & job_tokens) / max(1, min(len(job_tokens), 45))
    verb_bonus = min(20.0, len(proj_tokens & ACTION_VERBS) * 4.0)
    skill_overlap = 0.0
    if job_skills:
        res_set = {s.lower() for s in resume_skills}
        hits = sum(1 for s in job_skills if s.lower() in res_set)
        skill_overlap = (hits / len(job_skills)) * 40.0

    raw = min(100.0, overlap * 55.0 + verb_bonus + skill_overlap)
    return round(raw, 2)


def compute_education_alignment(resume_text: str, job_text: str) -> float:
    res_deg = _max_degree_level(resume_text)
    job_deg = _max_degree_level(job_text)
    if job_deg == 0:
        return 85.0 if res_deg >= 2 else 65.0
    if res_deg == 0:
        return 35.0
    if res_deg >= job_deg:
        return 95.0
    return round(max(40.0, (res_deg / job_deg) * 85.0), 2)


def compute_experience_alignment(resume_text: str, job_text: str) -> float:
    res_yrs = _max_years(resume_text)
    job_yrs = _max_years(job_text)
    if job_yrs == 0:
        # Entry-level or unspecified
        return 85.0 if res_yrs >= 0 else 75.0
    if res_yrs >= job_yrs:
        return 95.0
    ratio = res_yrs / max(1.0, job_yrs)
    return round(max(25.0, min(95.0, 25.0 + ratio * 70.0)), 2)


def extract_pair_features(
    resume_text: str,
    job_text: str,
    semantic_similarity: float,
    resume_skills: list[str] | None = None,
    job_required_skills: list[str] | None = None,
    job_preferred_skills: list[str] | None = None,
) -> dict:
    """Extract identical explainable feature dictionary for training and student prediction."""
    res_skills = resume_skills if resume_skills is not None else extract_skills_from_text(resume_text)
    req_skills = job_required_skills if job_required_skills is not None else extract_skills_from_text(job_text)
    pref_skills = job_preferred_skills or []

    skill_cmp = compare_skills(res_skills, req_skills, pref_skills, resume_text=resume_text)

    res_tokens = _tokenize_words(resume_text)
    job_tokens = _tokenize_words(job_text)
    union = res_tokens | job_tokens
    jaccard = (len(res_tokens & job_tokens) / len(union) * 100.0) if union else 0.0
    len_ratio = min(3.0, len(resume_text) / max(1.0, len(job_text))) * 33.33

    project_rel = compute_project_relevance(resume_text, job_text, res_skills, req_skills)
    structure = compute_structure_score(resume_text)
    edu_align = compute_education_alignment(resume_text, job_text)
    exp_align = compute_experience_alignment(resume_text, job_text)

    return {
        "skill_match_percent": skill_cmp["skill_match_percent"],
        "required_skill_coverage": skill_cmp["required_coverage"],
        "semantic_similarity": round(float(semantic_similarity), 2),
        "project_relevance": project_rel,
        "structure_score": structure,
        "education_alignment": edu_align,
        "experience_alignment": exp_align,
        "token_jaccard": round(jaccard, 2),
        "length_ratio": round(len_ratio, 2),
        "skill_comparison": skill_cmp,
    }


def extract_feature_matrix(
    resumes: list[str],
    jobs: list[str],
    vectorizer: TfidfVectorizer,
) -> np.ndarray:
    """Vectorized batch feature extraction with text-level skill caching for training/evaluation."""
    sem_sims = compute_semantic_similarity_batch(vectorizer, resumes, jobs)
    skill_cache: dict[str, list[str]] = {}
    for txt in set(resumes) | set(jobs):
        skill_cache[txt] = extract_skills_from_text(txt)

    rows: list[list[float]] = []
    for res_txt, job_txt, sim in zip(resumes, jobs, sem_sims):
        feats = extract_pair_features(
            res_txt,
            job_txt,
            float(sim),
            resume_skills=skill_cache[res_txt],
            job_required_skills=skill_cache[job_txt],
        )
        rows.append([float(feats[col]) for col in FEATURE_COLUMNS])
    return np.asarray(rows, dtype=np.float64)
